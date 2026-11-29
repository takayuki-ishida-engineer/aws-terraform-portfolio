"""CI-INT-01 fixed tests, implemented incrementally on the unmerged branch."""
import hashlib
import json
from datetime import datetime, timedelta, timezone
import tempfile
import zipfile
import unittest
from pathlib import Path

from integration_catalog import (CatalogError, select_shards, shard_catalog, verify_shards,
    checked_contract, validate_fragments, sha256_text, check_floor, check_generated, strict_json)
from integration_evidence import (EvidenceError, SOURCES, capture, target, verify,
    compare_closure, security_reassessment, verify_exact_readback, verify_postmerge_readback,
    repository_closure, git_tree, scoped_changes, security_gate)
from integration_provenance import (PRIMARY, SIGNER, ProvenanceError, bind_archive,
                                    manifest_digest, verify_status)


class ExternalReferenceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.env = {"GITHUB_REPOSITORY": "example/fixture", "GITHUB_RUN_ID": "123",
                    "GITHUB_RUN_ATTEMPT": "1", "GITHUB_JOB": "fixture", "GITHUB_SHA": "a" * 40,
                    "GITHUB_WORKFLOW_REF": "example/fixture/.github/workflows/ci.yml@refs/pull/1/merge"}
        for step, services in SOURCES.items():
            for service in services:
                target(self.root, service).write_bytes(b'{"fixture":true}\n')
                capture(self.root, step, service, self.env)

    def test_T24_five_external_data_exact_receipts(self):
        first = verify(self.root, "reference", self.env)
        second = verify(self.root, "lambda_workload", self.env)
        self.assertEqual({r["service"] for r in first + second}, {"ec2", "sso", "secretsmanager", "logs", "kms"})
        self.assertEqual(first[-1], second[0])
        for record in first + second:
            self.assertEqual(record["identity"]["GITHUB_RUN_ATTEMPT"], "1")
            self.assertEqual(len(record["sha256"]), 64)
            self.assertTrue(record["uri"].endswith("/" + record["service"] + ".json"))

    def test_T25_changed_external_bytes(self):
        target(self.root, "secretsmanager").write_bytes(b'{"fixture":false}\n')
        for step in SOURCES:
            with self.subTest(step=step), self.assertRaisesRegex(EvidenceError, "reference_bytes_changed:secretsmanager"):
                verify(self.root, step, self.env)


class ProvenanceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        self.archive = self.root / "fixture.zip"
        self.executable = self.root / "terraform"
        self.binary = b"synthetic executable bytes, never executed"
        with zipfile.ZipFile(self.archive, "w") as package:
            package.writestr("terraform", self.binary)
        self.executable.write_bytes(self.binary)
        self.executable.chmod(0o700)
        self.digest = hashlib.sha256(self.archive.read_bytes()).hexdigest()
        self.manifest = self.digest + "  fixture.zip\n"
        self.status = ("[GNUPG:] GOODSIG " + SIGNER[-16:] + " fixture\n"
                       "[GNUPG:] VALIDSIG " + SIGNER + " 2026-10-21 1792602083 0 4 0 1 8 00 " + PRIMARY)

    def test_T19_valid_signer_archive_binary_and_path(self):
        self.assertEqual(verify_status(self.status)["primary_fingerprint"], PRIMARY)
        expected = manifest_digest(self.manifest, self.archive.name, self.digest)
        record = bind_archive(self.archive, expected, self.executable, self.root)
        self.assertEqual(record["archive_binary_sha256"], hashlib.sha256(self.binary).hexdigest())
        self.assertEqual(record["archive_binary_sha256"], record["installed_binary_sha256"])
        self.assertNotEqual(record["archive_sha256"], record["installed_binary_sha256"])

    def test_T20_wrong_signer(self):
        with self.assertRaisesRegex(ProvenanceError, "wrong_manifest_signer"):
            verify_status(self.status.replace(PRIMARY, "0" * 40))

    def test_T21_wrong_archive_or_manifest_entry(self):
        with self.assertRaisesRegex(ProvenanceError, "duplicate_manifest_entry"):
            manifest_digest(self.manifest * 2, self.archive.name, self.digest)
        with self.assertRaisesRegex(ProvenanceError, "wrong_or_missing_archive_manifest_entry"):
            manifest_digest(self.manifest.replace("fixture.zip", "wrong.zip"), self.archive.name, self.digest)
        with self.assertRaisesRegex(ProvenanceError, "archive_digest_mismatch"):
            bind_archive(self.archive, "0" * 64, self.executable, self.root)

    def test_T22_wrong_executable_or_path(self):
        self.executable.write_bytes(b"altered binary")
        with self.assertRaisesRegex(ProvenanceError, "installed_binary_digest_mismatch"):
            bind_archive(self.archive, self.digest, self.executable, self.root)
        wrong = self.root / "terraform-wrapper"
        wrong.write_bytes(self.binary)
        wrong.chmod(0o700)
        with self.assertRaisesRegex(ProvenanceError, "unsafe_installed_executable_path"):
            bind_archive(self.archive, self.digest, wrong, self.root)


class ShardTests(unittest.TestCase):
    def setUp(self):
        self.mapping = {"steps": {"selectable": ["dev", "init", "consumer", "isolated"]},
                        "prerequisites": {"consumer": ["init"], "init": ["dev"]},
                        "companions": {"dev": ["init"]}, "max_changed_files": 300}
        self.groups = shard_catalog(self.mapping)
        self.selected = ["shard_consumer"]
        self.outcomes = {"shard_consumer": "success", "shard_isolated": "skipped"}

    def test_T10_prerequisite_and_companion_transitive_selection(self):
        report = select_shards(self.mapping, ["consumer"], changed_count=1, enumerated_count=1, complete=True)
        self.assertEqual(report["selected"], self.selected)
        self.assertEqual(report["shards"]["shard_consumer"], ["dev", "init", "consumer"])

    def test_T11_unknown_impacted_step(self):
        with self.assertRaisesRegex(CatalogError, "unknown_impacted_step"):
            select_shards(self.mapping, ["foreign"], changed_count=1, enumerated_count=1, complete=True)

    def test_T12_incomplete_300_plus(self):
        for count, enumerated, complete in [(301, 300, False), (301, 301, True), (10, 9, False)]:
            with self.subTest(count=count, enumerated=enumerated), self.assertRaisesRegex(CatalogError, "incomplete_impact_requires_verified_full"):
                select_shards(self.mapping, ["dev"], changed_count=count, enumerated_count=enumerated, complete=complete)

    def test_T13_complete_full_selection(self):
        report = select_shards(self.mapping, [], changed_count=301, enumerated_count=300, complete=False,
                               full=True, full_catalog_complete=True)
        self.assertEqual(set(report["selected"]), set(self.groups))
        import impact
        mapping = impact.load_map(impact.Tree())
        current = impact.sharded_report(mapping, {"selected": ["ci_policy"], "changed": [{}], "full_ci_required": True})
        with self.assertRaisesRegex(CatalogError, "unknown_impacted_step"):
            impact.sharded_report(mapping, {"selected": ["ci_policy", "foreign"], "changed": [{}], "full_ci_required": True})
        self.assertEqual(set(current["selected"]), set(mapping["steps"]["selectable"]))
        self.assertEqual(set(current["selected_shards"]), set(mapping["shard_partition"]))
        with self.assertRaisesRegex(CatalogError, "incomplete_impact_requires_verified_full"):
            select_shards(self.mapping, [], changed_count=301, enumerated_count=300, complete=False, full=True)

    def test_T14_exact_selected_unselected_results(self):
        self.assertTrue(verify_shards(self.groups, self.selected, self.outcomes))
        import impact
        mapping = impact.load_map(impact.Tree())
        report = impact.sharded_report(mapping, {"selected": ["ci_policy"], "changed": [{}], "full_ci_required": False,
                    "base": "a" * 40, "head": "b" * 40, "tested_tree": "c" * 40})
        self.assertEqual(report["selected_shards"], ["shard_terraform"])
        outputs = {key: json.dumps(report[key]) for key in ("selected", "selected_shards")}
        outputs.update({key: report[key] for key in ("base", "head", "tested_tree")})
        needs = {"plan": {"result": "success", "outputs": outputs},
                 "shard_terraform": {"result": "success"}, "shard_contracts": {"result": "skipped"}}
        self.assertEqual(impact.verify_job_results(report, needs, mapping)["status"], "passed")
        for name, outcome in (("shard_terraform", "skipped"), ("shard_contracts", "success"),
                              ("shard_terraform", "cancelled")):
            broken = {**needs, name: {"result": outcome}}
            with self.subTest(name=name, outcome=outcome), self.assertRaises(CatalogError):
                impact.verify_job_results(report, broken, mapping)
        with self.assertRaisesRegex(impact.ImpactError, "aggregate_job_inventory"):
            impact.verify_job_results(report, {key: value for key, value in needs.items()
                                              if key != "shard_contracts"}, mapping)
        with self.assertRaisesRegex(impact.ImpactError, "planner_commit_identity_mismatch"):
            impact.verify_job_results(report, {**needs, "plan": {"result": "success",
                     "outputs": {**outputs, "tested_tree": "d" * 40}}}, mapping)

    def test_T15_selected_skip(self):
        self.outcomes["shard_consumer"] = "skipped"
        with self.assertRaisesRegex(CatalogError, "wrong_shard_outcome"):
            verify_shards(self.groups, self.selected, self.outcomes)

    def test_T16_unselected_success(self):
        self.outcomes["shard_isolated"] = "success"
        with self.assertRaisesRegex(CatalogError, "wrong_shard_outcome"):
            verify_shards(self.groups, self.selected, self.outcomes)

    def test_T17_missing_shard(self):
        del self.outcomes["shard_isolated"]
        with self.assertRaisesRegex(CatalogError, "missing_or_foreign_shard"):
            verify_shards(self.groups, self.selected, self.outcomes)

    def test_T18_cancelled_failed_incomplete(self):
        for outcome in ["cancelled", "failure", "pending", None]:
            with self.subTest(outcome=outcome), self.assertRaisesRegex(CatalogError, "wrong_shard_outcome"):
                verify_shards(self.groups, self.selected, {**self.outcomes, "shard_consumer": outcome})


class CatalogTests(unittest.TestCase):
    def setUp(self):
        self.source = "a" * 40
        self.paths = ["infra/modules/kms_key/main.tf"]
        self.verification = {"schema": 1, "fu": "S1", "roots": ["kms"], "source_revision": self.source,
                             "checks": [{"suite": "fu_s1_native", "step": "iam", "paths": self.paths}]}
        self.counts = {"schema": 1, "fu": "S1", "source_revision": self.source,
                       "suites": {"fu_s1_native": {"tests": 2, "mutations": 1}}}
        self.contract = {"schema": 1, "fu_roots": {"S1": ["kms"]},
                         "registrations": {"S1": {"source_revision": self.source, "approval_ref": "AP-S1-FIXTURE",
                         "paths": self.paths, "roots": ["kms"]}}}
        self.bind()

    def bind(self):
        self.documents = {"tests/verification.d/S1.json": json.dumps(self.verification),
                          "tests/expected-counts.d/S1.json": json.dumps(self.counts)}
        approved = self.contract["registrations"]["S1"]
        approved["verification_sha256"] = sha256_text(self.documents["tests/verification.d/S1.json"])
        approved["counts_sha256"] = sha256_text(self.documents["tests/expected-counts.d/S1.json"])

    def validate(self):
        raw = json.dumps(self.contract)
        return validate_fragments(checked_contract(raw, sha256_text(raw)), self.documents,
                                  self.paths, ["iam"], {"ci_policy"})

    def test_T01_valid_catalog_and_count_fragments(self):
        report = self.validate()
        self.assertEqual(report["counts"], self.counts["suites"])
        self.assertEqual(report["path_steps"], {self.paths[0]: ["iam"]})

    def test_T02_unknown_fragment(self):
        self.documents["tests/verification.d/S2.json"] = "{}"
        with self.assertRaisesRegex(CatalogError, "unknown_or_missing_fragment"):
            self.validate()

    def test_T03_duplicate_owner_or_key(self):
        with self.assertRaisesRegex(CatalogError, "duplicate_json_key"):
            strict_json('{"S1": {}, "S1": {}}')
        self.verification["checks"].append(self.verification["checks"][0].copy())
        self.bind()
        with self.assertRaisesRegex(CatalogError, "duplicate_or_invalid_suite"):
            self.validate()

    def test_T04_missing_required_field(self):
        del self.verification["roots"]
        self.bind()
        with self.assertRaisesRegex(CatalogError, "verification:fields"):
            self.validate()

    def test_T05_wrong_trusted_source_binding(self):
        raw = json.dumps(self.contract)
        with self.assertRaisesRegex(CatalogError, "catalog_source_digest_mismatch"):
            checked_contract(raw, "0" * 64)
        self.documents["tests/verification.d/S1.json"] += " "
        with self.assertRaisesRegex(CatalogError, "fragment_source_digest_mismatch"):
            self.validate()

    def test_T06_exact_unchanged_floor(self):
        import expected_counts
        import impact
        root = Path(__file__).resolve().parents[2]
        contract = json.loads((root / "scripts/ci/integration_contract.json").read_text())
        counts = expected_counts.parse((root / expected_counts.COUNTS_FILE).read_text())["suites"]
        self.assertTrue(check_floor(contract, impact.load_map(impact.Tree()), counts))
        self.assertEqual({suite: counts[suite] for suite in contract["baseline_counts"]},
                         contract["baseline_counts"])
        self.assertEqual(counts["ci_policy"], {"tests": 73, "mutations": 97})

    def test_T07_count_decrease(self):
        import expected_counts
        import impact
        root = Path(__file__).resolve().parents[2]
        contract = json.loads((root / "scripts/ci/integration_contract.json").read_text())
        counts = expected_counts.parse((root / expected_counts.COUNTS_FILE).read_text())["suites"]
        counts["ci_policy"]["tests"] -= 1
        with self.assertRaisesRegex(CatalogError, "baseline_count_reduction"):
            check_floor(contract, impact.load_map(impact.Tree()), counts)

    def test_T08_deterministic_generated_readback(self):
        import pr_safety_workflow
        root = Path(__file__).resolve().parents[2]
        observed = (root / ".github/workflows/pr-safety-ci.yml").read_text()
        self.assertTrue(check_generated(pr_safety_workflow.generate(), observed))
        import impact
        workflow = impact.yaml.safe_load(observed)
        jobs = workflow["jobs"]
        self.assertEqual(set(jobs), {"plan", "shard_terraform", "shard_contracts", "pr-safety"})
        self.assertEqual(jobs["pr-safety"]["name"], "PR Safety CI")
        self.assertEqual(jobs["pr-safety"]["needs"], ["plan", "shard_contracts", "shard_terraform"])
        self.assertEqual(jobs["pr-safety"]["if"], "$" + "{{ always() }}")
        self.assertNotIn("if", jobs["plan"])
        for shard in ("shard_terraform", "shard_contracts"):
            self.assertEqual(jobs[shard]["needs"], ["plan"])
            self.assertEqual(jobs[shard]["if"], "$" + "{{ contains(fromJSON(needs.plan.outputs.selected_shards), '" + shard + "') }}")

    def test_T09_generated_drift(self):
        import pr_safety_workflow
        expected = pr_safety_workflow.generate()
        with self.assertRaisesRegex(CatalogError, "generated_workflow_drift"):
            check_generated(expected, expected + "# drift\n")

    def test_T23_first_invocation_ordering(self):
        root = Path(__file__).resolve().parents[2]
        for name in ("terraform-offline-ci.yml", "pr-safety-ci.yml"):
            text = (root / ".github/workflows" / name).read_text()
            proof = text.index('python3 scripts/ci/integration_provenance.py "$provenance_dir"')
            invocation = text.index("          terraform version")
            self.assertLess(proof, invocation)
            self.assertNotRegex(text[:proof], r"(?m)^\s*terraform\s+(?:version|init|fmt|validate|test|plan|apply)\b")


class TrustTests(unittest.TestCase):
    def setUp(self):
        self.closure = {"executables": ["python3"], "actions": ["checkout@fixture"],
                        "downloads": ["fixture"], "imports": ["json"], "locks": ["fixture:sha"],
                        "repository_paths": ["fixture.py"], "unknown": []}
        self.expected = {"repository": "example/fixture", "pr": 1, "branch": "impl/test",
                         "head": "a" * 40, "base": "b" * 40, "tested_commit": "c" * 40,
                         "tree": "d" * 40, "run": 10, "attempt": 1, "workflow": "terraform-offline-ci.yml",
                         "check": "Credential-free Terraform validation", "app": 15368,
                         "actor": "fixture", "event": "pull_request"}
        self.observed = {**self.expected, "state": "open", "status": "completed", "conclusion": "success",
                         "parents": [self.expected["base"], self.expected["head"]], "threads": [],
                         "active_runs": [], "check_conclusion": "success", "check_head": self.expected["head"],
                         "mode": "FULL", "offline_contracts": "success"}
        self.core = json.loads((Path(__file__).parent / "integration_contract.json").read_text())["core"]
        self.risk = {"closure_sha256": self.core["closure_zip_sha256"],
                     "finding_index_sha256": self.core["finding_index_sha256"],
                     "m1_m2_sha256": self.core["m1_m2_zip_sha256"],
                     "dispositions": self.core["dispositions"], "trigger_events": []}
        self.now = datetime.now(timezone.utc)

    def test_T26_unchanged_core_closure(self):
        self.assertTrue(compare_closure(self.closure, self.closure.copy()))
        root = Path(__file__).resolve().parents[2]
        contract = json.loads((root / "scripts/ci/integration_contract.json").read_text())
        # Hosted positive exercises the actual fixed repository inventory, not
        # a candidate-authored stand-in; no verifier executable is invoked.
        self.assertEqual(repository_closure(root, contract)["unknown"], 0)

    def test_T27_unknown_executable_action_download(self):
        for key in ("executables", "actions", "downloads", "imports", "locks", "repository_paths", "unknown"):
            with self.subTest(key=key), self.assertRaises(EvidenceError):
                compare_closure(self.closure, {**self.closure, key: self.closure[key] + ["foreign"]})
        root = Path(__file__).resolve().parents[2]
        contract = json.loads((root / "scripts/ci/integration_contract.json").read_text())
        def changed_tree(folder, revision):
            rows = git_tree(folder, revision)
            if revision == "HEAD":
                rows["scripts/ci/unapproved-new-tool.py"] = ("100644", "blob", "f" * 40)
            return rows
        with self.assertRaisesRegex(EvidenceError, "unqualified_repository_delta"):
            repository_closure(root, contract, tree_reader=changed_tree)

    def test_T28_fixed_finding_scope_and_reevaluation_trigger(self):
        self.assertTrue(security_reassessment(self.core, self.risk, self.now, self.now + timedelta(minutes=1)))
        for trigger in self.core["triggers"]:
            with self.subTest(trigger=trigger), self.assertRaisesRegex(EvidenceError, "security_reevaluation_required"):
                security_reassessment(self.core, {**self.risk, "trigger_events": [trigger]},
                                      self.now, self.now + timedelta(minutes=1))

    def test_T29_stale_disposition_reuse(self):
        with self.assertRaisesRegex(EvidenceError, "security_readback_stale"):
            security_reassessment(self.core, self.risk, self.now - timedelta(days=2), self.now - timedelta(days=1))
        with self.assertRaisesRegex(EvidenceError, "security_scope_changed"):
            security_reassessment(self.core, {**self.risk, "closure_sha256": "0" * 64},
                                  self.now, self.now + timedelta(minutes=1))

    def test_T30_exact_run_attempt_head_base_tree_app(self):
        self.assertTrue(verify_exact_readback(self.expected, self.observed))

    def test_T31_reject_foreign_identity_queue_cancel_replay(self):
        for key, value in (("run", 11), ("attempt", 2), ("head", "f" * 40), ("base", "f" * 40),
                           ("tree", "f" * 40), ("app", 1), ("status", "queued"),
                           ("conclusion", "cancelled"), ("active_runs", [11]), ("mode", "IMPACT"),
                           ("check_head", "e" * 40), ("offline_contracts", "failure")):
            with self.subTest(key=key), self.assertRaises(EvidenceError):
                verify_exact_readback(self.expected, {**self.observed, key: value})

    def test_T32_post_squash_parent_tree_and_review(self):
        self.assertTrue(verify_postmerge_readback(self.expected["base"], self.expected["tree"],
                        {"parents": [self.expected["base"]], "tree": self.expected["tree"]}))
        with self.assertRaisesRegex(EvidenceError, "postmerge_parent_or_tree_mismatch"):
            verify_postmerge_readback(self.expected["base"], self.expected["tree"],
                                      {"parents": [self.expected["head"]], "tree": self.expected["tree"]})
        with self.assertRaisesRegex(EvidenceError, "unresolved_review_or_active_queue"):
            verify_exact_readback(self.expected, {**self.observed, "threads": ["unresolved"]})


class ClosureRegressionTests(unittest.TestCase):
    """F3/F4: predeclared T33–T36, two positive and two negative cases."""
    def setUp(self):
        self.root = Path(__file__).resolve().parents[2]
        self.contract = json.loads((self.root / "scripts/ci/integration_contract.json").read_text())
        self.core = self.contract["core"]
        self.scope = self.core["closure"]
        self.risk = self.scope["security_record"]["readback"]
        self.checked = datetime.fromisoformat(self.scope["security_record"]["checked_at"])
        self.until = datetime.fromisoformat(self.scope["security_record"]["valid_until"])
        self.after = self.until + timedelta(seconds=1)

    def test_T33_nonclosure_fu_and_evidence_changes_allowed(self):
        current = git_tree(self.root, "HEAD")
        synthetic_base = "a" * 40
        additions = {"infra/modules/example/main.tf": ("100644", "blob", "b" * 40),
                     "docs/evidence/example.json": ("100644", "blob", "c" * 40)}
        def changed_tree(folder, revision):
            if revision == synthetic_base:
                return current.copy()
            if revision == "HEAD":
                return {**current, **additions}
            return git_tree(folder, revision)
        result = repository_closure(self.root, self.contract, tree_reader=changed_tree,
                                    current_base=synthetic_base, now=self.after)
        self.assertEqual(result["unknown"], 0)
        self.assertEqual(result["current_closure_changes"], [])
        self.assertEqual(result["security_status"], "SECURITY_REASSESSMENT_DUE")

    def test_T34_unapproved_closure_changes_rejected(self):
        for path in ("scripts/ci/new.py", ".github/workflows/new.yml",
                     "scripts/repository-hygiene/new.py", "infra/new/.terraform.lock.hcl"):
            with self.subTest(path=path):
                def changed_tree(folder, revision):
                    rows = git_tree(folder, revision)
                    if revision == "HEAD":
                        rows[path] = ("100644", "blob", "f" * 40)
                    return rows
                with self.assertRaisesRegex(EvidenceError, "unqualified_repository_delta"):
                    repository_closure(self.root, self.contract, tree_reader=changed_tree,
                                       current_base="a" * 40, now=self.after)

    def test_T35_expired_record_unchanged_closure_is_due_not_accepted(self):
        self.assertEqual(security_gate(self.core, self.risk, self.checked, self.until,
                                      False, now=self.after), "SECURITY_REASSESSMENT_DUE")
        self.assertEqual(security_gate(self.core, self.risk, self.checked, self.until,
                                      False, now=self.until), "FIXED_RECORD_BOUND")

    def test_T36_expired_record_changed_closure_and_bad_scope_rejected(self):
        for path in ("scripts/ci/integration_evidence.py", ".github/workflows/pr-safety-ci.yml",
                     "tests/expected-counts.json"):
            changed = scoped_changes({}, {path: ("100644", "blob", "f" * 40)}, self.scope)
            self.assertEqual(changed, {path})
            with self.assertRaisesRegex(EvidenceError, "security_readback_stale"):
                security_gate(self.core, self.risk, self.checked, self.until,
                              bool(changed), now=self.after)
        with self.assertRaisesRegex(EvidenceError, "security_scope_changed"):
            security_gate(self.core, {**self.risk, "closure_sha256": "0" * 64},
                          self.checked, self.until, False, now=self.after)
        with self.assertRaisesRegex(EvidenceError, "security_reevaluation_required"):
            security_gate(self.core, {**self.risk, "trigger_events": ["new_advisory"]},
                          self.checked, self.until, False, now=self.after)


# Fixed, predeclared mutation-case identities from the approved manifest.
MUTATION_IDS = frozenset(("T02", "T03", "T04", "T05", "T07", "T09", "T11", "T12", "T15",
                          "T16", "T17", "T20", "T21", "T22", "T25", "T27", "T29", "T34", "T36"))


class IntegrationResult(unittest.TextTestResult):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.passed_ids = set()

    def addSuccess(self, test):
        super().addSuccess(test)
        case_id = test._testMethodName.split("_")[1]
        if case_id in self.passed_ids:
            raise AssertionError("duplicate integration test identity")
        self.passed_ids.add(case_id)


def run_contract(expected):
    suite = unittest.defaultTestLoader.loadTestsFromModule(__import__(__name__))
    result = unittest.TextTestRunner(verbosity=2, resultclass=IntegrationResult).run(suite)
    expected_ids = {"T%02d" % i for i in range(1, 37)}
    if (not result.wasSuccessful() or result.skipped or result.expectedFailures or result.unexpectedSuccesses
            or result.testsRun != expected["tests"] or result.passed_ids != expected_ids
            or len(result.passed_ids & MUTATION_IDS) != expected["mutations"]):
        raise SystemExit("CI-INT contract tests failed, skipped, duplicated or changed reviewed identities/counts.")
    print("CI-INT contract fixtures passed:", result.testsRun, "- fixed negative cases detected:",
          len(result.passed_ids & MUTATION_IDS))


if __name__ == "__main__":
    from expected_counts import load
    run_contract(load("ci_int_contract"))
