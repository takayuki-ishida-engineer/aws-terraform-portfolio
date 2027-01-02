"""CI-INT-01 fixed tests, implemented incrementally on the unmerged branch."""
from contextlib import contextmanager
import hashlib
import io
import subprocess
import tarfile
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
                                    install_archive, manifest_digest, verify_status)


REVIEWED_MAIN = "9eaf64c91d5732add30ccd8f6ac728db5699c437"


@contextmanager
def historical_closure_fixture():
    """Run the unmodified closure check on exact protected Git bytes."""
    from unittest.mock import patch
    from integration_provenance import GPG_BINARY_PINS
    repository = Path(__file__).resolve().parents[2]
    raw = subprocess.check_output(["git", "--no-replace-objects", "archive", REVIEWED_MAIN],
                                  cwd=repository)
    frozen = git_tree(repository, REVIEWED_MAIN)

    def snapshot(_root, rev):
        return frozen.copy() if rev == "HEAD" else git_tree(repository, rev)

    with tempfile.TemporaryDirectory(prefix="closure-history-") as scratch:
        with tarfile.open(fileobj=io.BytesIO(raw)) as archive:
            archive.extractall(scratch, filter="data")
        root = Path(scratch)
        contract = json.loads((root / "scripts/ci/integration_contract.json").read_text())
        # Git/source/inventory inputs remain real. Only the installed Runner
        # binary readback is represented here; the installer checks it separately.
        with patch("integration_evidence.qualified_executables",
                   return_value=sorted(path + "=" + pin for path, pin in GPG_BINARY_PINS.items())):
            yield root, contract, snapshot


def registered_impact_inputs(*, cover_candidate=False):
    from impact import Tree
    from main_fu_registry import ANCHOR, DIRECTORIES, INVENTORY, WRITER_CATALOG, digest, draft_inventory, path
    current = Tree()
    rows = draft_inventory(current.read, current.fileset)
    approved = {
        "schema": "main-fu-source-full-v1",
        "delta_sha256": "a" * 64,
        "decision": "OD-TEST-SOURCE-REGISTRY",
        "version": 1,
        "expires_at": "2090-01-01T00:00:00+00:00",
        "inventory_sha256": digest(current.read(INVENTORY)),
        "authorized_rows": {
            fu: {"status": "AUTHORIZED_FOR_FULL_CI", "gates": row["gates"],
                 "fragment_sha256": {kind: digest(current.read(path(kind, fu))) for kind in DIRECTORIES}}
            for fu, row in rows.items()
        },
        "exact_writers": {name: writer for name, writer in registered_fixture_paths(cover_candidate)},
    }
    text = json.dumps(approved)
    return current.with_files({ANCHOR: text}), Tree(REVIEWED_MAIN).with_files({ANCHOR: text, WRITER_CATALOG: current.read(WRITER_CATALOG)})


def registered_fixture_paths(cover_candidate):
    from main_fu_registry import exclusive_writer, path, WRITER_CATALOG
    root = Path(__file__).resolve().parents[2]
    names = {path("verification", "A3")}
    if cover_candidate:
        output = subprocess.check_output(["git", "diff", "--name-only", REVIEWED_MAIN], text=True, cwd=root)
        names.update(output.splitlines())
    rules = json.loads((root / WRITER_CATALOG).read_bytes())["writer_catalog"]["rules"]
    result = []
    for name in sorted(names):
        try:
            result.append((name, exclusive_writer(rules, name)))
        except CatalogError as error:
            if not str(error).startswith(("main_fu_source_writer_unassigned:", "main_fu_source_writer_not_exclusive:")):
                raise
    return result


@contextmanager
def registered_impact_fixture(*, cover_candidate=False):
    from unittest.mock import patch
    from main_fu_registry import path
    # Only event/object identities are synthetic. The production registry
    # validates the exact candidate's inventory, tests, and fragments.
    with (patch("main_fu_registry.candidate_delta", return_value="a" * 64),
          patch("main_fu_registry.candidate_entries",
                return_value=[[name, None, ("100644", "blob", "b" * 40)]
                              for name, _ in registered_fixture_paths(cover_candidate)])):
        yield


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


    def test_T143_install_authenticated_binary_only(self):
        with zipfile.ZipFile(self.archive, "a") as package:
            package.writestr("../../outside", "unrelated entry")
        pin = hashlib.sha256(self.archive.read_bytes()).hexdigest()
        actual = install_archive(self.archive, pin, self.root, self.root)
        binary = self.root / "bin/terraform"
        self.assertEqual(binary.read_bytes(), self.binary)
        self.assertEqual(binary.stat().st_mode & 0o777, 0o700)
        self.assertEqual(actual["installed_path"], str(binary))
        self.assertEqual(list(binary.parent.iterdir()), [binary])

    def test_T144_refuse_unverified_archive_or_existing_install(self):
        with self.assertRaisesRegex(ProvenanceError, "archive_digest_mismatch"):
            install_archive(self.archive, "0" * 64, self.root, self.root)
        self.assertFalse((self.root / "bin").exists())
        (self.root / "bin").mkdir()
        occupied = self.root / "bin/terraform"
        occupied.write_bytes(b"existing")
        with self.assertRaises(FileExistsError):
            install_archive(self.archive, self.digest, self.root, self.root)
        self.assertEqual(occupied.read_bytes(), b"existing")


    def test_T145_protected_closure_transaction_identity(self):
        from copy import deepcopy
        from integration_evidence import requalification_scope_sha256, require_current_requalification, security_reassessment

        base = "a" * 40
        original = {"core": {"closure_zip_sha256": "a" * 64, "finding_index_sha256": "b" * 64,
                             "m1_m2_zip_sha256": "c" * 64,
                             "dispositions": {"FIXED": 88, "UNDER_INVESTIGATION": 0}}}
        core = original["core"]
        readback = {"closure_sha256": core["closure_zip_sha256"], "finding_index_sha256": core["finding_index_sha256"],
                    "m1_m2_sha256": core["m1_m2_zip_sha256"], "dispositions": core["dispositions"],
                    "trigger_events": []}
        core["closure"] = {"decision": "HISTORICAL", "delta_blobs": {"fixture": "a" * 40},
                           "inventory": {"imports": []},
                           "security_record": {"checked_at": "2026-12-01T00:00:00+00:00", "readback": readback}}
        require_current_requalification(original, deepcopy(original), protected_base=base)
        changed = deepcopy(original)
        scope = changed["core"]["closure"]
        scope["decision"] = "OD-INDEPENDENT-REQUALIFICATION"
        scope["delta_blobs"]["fixture"] = "b" * 40
        record = scope["security_record"]
        record.update(checked_at="2026-12-02T00:00:00+00:00", valid_until="2026-12-09T00:00:00+00:00")
        with self.assertRaisesRegex(EvidenceError, "requalification_scope_missing"):
            require_current_requalification(original, changed, protected_base=base)
        approval = {"protected_base": base, "decision": scope["decision"],
                    "scope_sha256": requalification_scope_sha256(scope, base)}
        record["requalification"] = approval
        require_current_requalification(original, changed, protected_base=base)
        require_current_requalification(changed, deepcopy(changed), protected_base="d" * 40)
        checked, until = [datetime.fromisoformat(record[key]) for key in ("checked_at", "valid_until")]
        self.assertTrue(security_reassessment(changed["core"], record["readback"], checked, until, now=checked))
        with self.assertRaisesRegex(EvidenceError, "requalification_base_mismatch"):
            require_current_requalification(original, changed, protected_base="d" * 40)
        for key, value in (("delta_blobs", {"fixture": "c" * 40}), ("inventory", {"imports": ["json"]})):
            with self.subTest(key=key):
                drift = deepcopy(changed)
                drift["core"]["closure"][key] = value
                with self.assertRaisesRegex(EvidenceError, "requalification_scope_mismatch"):
                    require_current_requalification(original, drift, protected_base=base)
        for key, value in (("valid_until", "2026-12-10T00:00:00+00:00"),
                           ("checked_at", "2026-12-01T00:00:00+00:00")):
            with self.subTest(key=key):
                drift = deepcopy(changed)
                drift["core"]["closure"]["security_record"][key] = value
                with self.assertRaisesRegex(EvidenceError, "requalification_scope_mismatch"):
                    require_current_requalification(original, drift, protected_base=base)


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
        self.assertEqual(report["selected_shards"], ["shard_contracts", "shard_terraform"])
        report.update(always=mapping["steps"]["always"], changed=[{"status":"M", "path":"README.md"}],
                      identity={"pr": 1}, artifacts={})
        report["plan_sha256"] = impact.plan_hash(report, mapping)
        needs = fixture_jobs(report, mapping)
        outputs = needs["plan"]["outputs"]
        self.assertEqual(impact.verify_job_results(report, needs, mapping)["status"], "passed")
        for name, outcome in (("shard_terraform", "skipped"), ("shard_registry", "success"),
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
        from integration_catalog import require_inactive_writer_transition
        key = "prod_writer_transition"
        inactive = {"schema": "prod-writer-transition-v1", "active_epoch": 0,
                    "pending": None, "consumed": []}
        current = {key: inactive}
        require_inactive_writer_transition({}, {})
        require_inactive_writer_transition({}, current)
        require_inactive_writer_transition(current, current)
        with self.assertRaises(CatalogError):
            require_inactive_writer_transition(current, {})
        for patch in ({"active_epoch": False}, {"active_epoch": 1}, {"pending": {}},
                      {"consumed": ["id"]}, {"extra": 0}, {"schema": "unknown"}):
            with self.assertRaises(CatalogError):
                require_inactive_writer_transition(current, {key: dict(inactive, **patch)})
        from main_fu_registry import writer_edge
        from test_main_fu_registry import writer_fixture
        a, b, c, control, delta, now = writer_fixture()
        with self.subTest(stage="CTRL"):
            require_inactive_writer_transition(a, a)
        with self.subTest(stage="REG"):
            self.assertEqual(writer_edge(a, b, "a" * 40, control, now), "B")
        with self.subTest(stage="ACCEPT"):
            self.assertEqual(writer_edge(b, c, "b" * 40, delta, now), "C")
        for case, first, last, parent, entries in (
                ("self-authorization", a, c, "a", delta), ("mixed", a, b, "a", delta),
                ("third", b, c, "b", delta + [("third", *delta[1][1:])]),
                ("unrelated", b, dict(c, extra=1), "b", delta),
                ("readback", b, c, "a", delta), ("consume-only", b, c, "b", control)):
            with self.subTest(case=case), self.assertRaises((EvidenceError, CatalogError)):
                writer_edge(first, last, parent * 40, entries, now)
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
        self.assertEqual(counts["ci_policy"], {"tests": 75, "mutations": 100})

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
        self.assertEqual(set(jobs), {"plan", "shard_terraform", "shard_contracts", "shard_registry", "shard_runtime",
                                     "shard_runtime_apply", "pr-safety"})
        self.assertEqual(jobs["pr-safety"]["name"], "PR Safety CI")
        self.assertEqual(jobs["pr-safety"]["needs"], ["plan", "shard_contracts", "shard_registry", "shard_runtime",
                                                      "shard_runtime_apply", "shard_terraform"])
        self.assertEqual(jobs["pr-safety"]["if"], "$" + "{{ always() }}")
        self.assertNotIn("if", jobs["plan"])
        self.assertEqual(pr_safety_workflow.generate_lane_tasks().encode(),
                         (root / "scripts/ci/terraform_lane_tasks.sh").read_bytes())
        for shard in ("shard_terraform", "shard_contracts", "shard_registry", "shard_runtime", "shard_runtime_apply"):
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
            proof = text.index('python3 scripts/ci/integration_provenance.py --install "$provenance_dir"')
            invocation = text.index("          terraform version")
            self.assertLess(text.index("        id: terraform"), proof)
            self.assertLess(proof, text.index("        id: format"))
            self.assertLess(text.index("        id: format"), invocation)
            self.assertNotIn("hashicorp/setup-terraform@", text)
            if name == "pr-safety-ci.yml":
                import impact
                jobs = impact.yaml.safe_load(text)["jobs"]
                for jid, first in (("plan", "format"), ("shard_registry", "integration_contracts"),
                                   ("shard_terraform", "format")):
                    sequence = jobs[jid]["steps"]
                    install = next(i for i,s in enumerate(sequence) if s.get("id") == "terraform")
                    self.assertIn("integration_provenance.py --install", sequence[install]["run"])
                    self.assertLess(install, next(i for i,s in enumerate(sequence) if s.get("id") == first))
                    for entry in sequence[:install]:
                        self.assertNotRegex(entry.get("run", ""), r"(?m)^\s*terraform\s+")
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
        with historical_closure_fixture() as (root, contract, tree):
            result = repository_closure(root, contract, tree_reader=tree, current_base=REVIEWED_MAIN)
        self.assertEqual(result["unknown"], 0)
        self.assertEqual(result["comparison_base"], REVIEWED_MAIN)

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
        synthetic_base = "a" * 40
        additions = {"infra/modules/example/main.tf": ("100644", "blob", "b" * 40),
                     "docs/evidence/example.json": ("100644", "blob", "c" * 40)}
        with historical_closure_fixture() as (root, contract, tree):
            current = tree(root, "HEAD")
            def changed_tree(folder, revision):
                if revision == synthetic_base:
                    return current.copy()
                if revision == "HEAD":
                    return {**current, **additions}
                return tree(folder, revision)
            result = repository_closure(root, contract, tree_reader=changed_tree,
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


# Fixed T37-T77 from R1 and approved M-1; appended to test_ci_integration.py.
import copy
import os
from types import SimpleNamespace
from unittest.mock import patch
import integration_premerge as premerge


class CIFixAPI:
    repo = "fixture/portfolio"
    def __init__(self):
        self.base, self.head, self.merge = "a"*40, "b"*40, "c"*40
        self.bt, self.ht = "d"*40, "e"*40
        self.path = "docs/step3/proof-01.md"
        self.base_ref, self.branch = "integration/proof-01", "impl/proof-01"
        self.repo_data = {"id": 123, "full_name": self.repo}
        self.raw = {"number":7,"state":"open","base":{"ref":self.base_ref,"sha":self.base,"repo":self.repo_data},"head":{"ref":self.branch,"sha":self.head,"repo":self.repo_data},"merge_commit_sha":self.merge,"changed_files":1}
        self.event = {"number":7,"action":"opened","repository":self.repo_data,"pull_request":copy.deepcopy(self.raw)}
        self.rows = {"/pulls/7":self.raw,"/git/ref/heads/"+self.base_ref:{"ref":"refs/heads/"+self.base_ref,"object":{"sha":self.base}},
            "/compare/"+self.base+"..."+self.head:{"behind_by":0,"merge_base_commit":{"sha":self.base}},
            "/git/commits/"+self.base:{"sha":self.base,"tree":{"sha":self.bt},"parents":[]},
            "/git/commits/"+self.head:{"sha":self.head,"tree":{"sha":self.ht},"parents":[{"sha":self.base}]},
            "/git/commits/"+self.merge:{"sha":self.merge,"tree":{"sha":self.ht},"parents":[{"sha":self.base},{"sha":self.head}]},
            "/git/trees/"+self.bt+"?recursive=1":{"sha":self.bt,"truncated":False,"tree":[]},
            "/git/trees/"+self.ht+"?recursive=1":{"sha":self.ht,"truncated":False,"tree":[{"path":self.path,"mode":"100644","type":"blob","sha":"f"*40}]}}
        self.runs, self.jobs, self.checks = {}, {}, {}
        for i,(name,(wf,_)) in enumerate(premerge.CHECKS.items(),1):
            rid,jid,suite = 100+i,200+i,300+i
            run = {"id":rid,"run_attempt":1,"path":wf,"event":"pull_request","head_sha":self.head,"head_branch":self.branch,"repository":self.repo_data,"head_repository":self.repo_data,"status":"completed","conclusion":"success","check_suite_id":suite,"created_at":"2026-11-29T10:00:00Z","pull_requests":[]}
            job = {"id":jid,"name":name,"run_id":rid,"run_attempt":1,"head_sha":self.head,"status":"completed","conclusion":"success","check_run_url":f"https://api.github.com/repos/{self.repo}/check-runs/{jid}"}
            check = {"id":jid,"name":name,"app":{"id":15368},"check_suite":{"id":suite},"head_sha":self.head,"status":"completed","conclusion":"success","details_url":f"https://github.com/{self.repo}/actions/runs/{rid}/job/{jid}"}
            check["pull_requests"] = [copy.deepcopy(self.raw)]
            self.runs[name],self.jobs[name],self.checks[name] = run,[job],[check]
            self.rows[f"/actions/runs/{rid}"]=copy.deepcopy(run)
        self.statuses=[]
        self.contract={"integration_manifests":{"OD-PROOF-FIXTURE":{"base_ref":self.base_ref,"head_ref":self.branch,"paths":[self.path],"one_shot":True}}}
    def get(self,path):
        import urllib.parse
        if path in self.rows:return copy.deepcopy(self.rows[path])
        q=urllib.parse.urlsplit(path);query=urllib.parse.parse_qs(q.query); route=q.path
        if route.startswith("/actions/workflows/"):
            rows=[x for x in self.runs.values() if x["path"].rsplit("/",1)[1] == route.split("/")[3]]
            # A wrong path is still delivered by the known requested workflow endpoint.
            if not rows:
                name=next(k for k,(p,_) in premerge.CHECKS.items() if p.rsplit("/",1)[1]==route.split("/")[3]);rows=[self.runs[name]]
            return {"total_count":len(rows),"workflow_runs":copy.deepcopy(rows)}
        if route.endswith("/jobs"):
            rid=int(route.split("/")[3]);rows=next(v for k,v in self.jobs.items() if self.runs[k]["id"]==rid)
            return {"total_count":len(rows),"jobs":copy.deepcopy(rows)}
        if route.endswith("/check-runs"):
            rows=self.checks[query["check_name"][0]];return {"total_count":len(rows),"check_runs":copy.deepcopy(rows)}
        if route.endswith("/statuses"):return copy.deepcopy(self.statuses)
        if route=="/pulls":return []
        raise AssertionError("unexpected fixture API path "+path)


class CIFixTests(unittest.TestCase):
    def setUp(self):
        self.api=CIFixAPI()
        self.pr,self.delta=premerge.bind_pull(self.api,self.api.event,self.api.base)
    def bind(self,**kw):
        return premerge.bind_template(self.api.contract,**({"pr":self.pr,"delta":self.delta,"current_base":self.api.base,"expected_repo":self.api.repo,"history":[]}|kw))
    def ci(self,name="PR Safety CI"):
        return premerge.latest_ci_run(self.api,self.pr,name,premerge.CHECKS[name][0])
    def reject(self,reason,fn,*args,**kw):
        with self.assertRaisesRegex(premerge.Refusal,reason):fn(*args,**kw)
    def test_T37_exact(self):
        self.assertEqual(self.bind()["tree"],self.api.ht)
        self.assertEqual(self.ci()["app"],15368)
        self.assertEqual(self.ci("static-contracts")["tree"],self.api.ht)
        self.assertTrue(premerge.verify_status_history(self.api,self.pr,901,1))
    def test_T38_ci_path(self):
        self.delta["entries"][0]["path"]="scripts/ci/impact.py";self.reject("unsafe_delta",self.bind)
    def test_T39_workflow_path(self):
        self.delta["entries"][0]["path"]=".github/workflows/fake.yml";self.reject("unsafe_delta",self.bind)
        self.api.rows["/git/trees/"+self.api.ht+"?recursive=1"]["tree"][0]["path"]=".github/workflows/fake.yml"
        self.reject("workflow_changed",premerge.bind_pull,self.api,self.api.event,self.api.base)
    def test_T40_hygiene_path(self):
        self.delta["entries"][0]["path"]="scripts/repository-hygiene/new.py";self.reject("unsafe_delta",self.bind)
    def test_T41_foreign_suite(self):
        self.api.checks["PR Safety CI"].append({**self.api.checks["PR Safety CI"][0],"id":999,"check_suite":{"id":999}});self.reject("foreign_check_suite_or_app",self.ci)
    def test_T42_foreign_app(self):
        self.api.checks["PR Safety CI"][0]["app"]["id"]=9;self.reject("foreign_check_suite_or_app",self.ci)
    def test_T43_wrong_workflow(self):
        self.api.runs["PR Safety CI"]["path"]=".github/workflows/fake.yml";self.reject("run_identity",self.ci)
    def test_T44_wrong_event(self):
        self.api.runs["PR Safety CI"]["event"]="workflow_dispatch";self.reject("run_identity",self.ci)
    def test_T45_strict_ancestor(self):
        self.api.rows["/compare/"+self.api.base+"..."+self.api.head]["behind_by"]=1;self.reject("base_not_ancestor",premerge.bind_pull,self.api,self.api.event,self.api.base)
    def test_T46_stale_base(self):
        self.api.rows["/git/ref/heads/"+self.api.base_ref]["object"]["sha"]="f"*40;self.reject("stale_base",premerge.bind_pull,self.api,self.api.event,self.api.base)
    def test_T47_foreign_base(self):
        self.api.raw["base"]["ref"]="integration/other";self.reject("invalid_pr",premerge.current_pr,self.api,self.api.event,self.api.base)
    def test_T48_exact_manifest_and_reuse(self):
        self.api.contract["integration_manifests"]["OD-PROOF-FIXTURE"]["paths"].append("docs/foreign.md");self.reject("writer_scope_mismatch",self.bind)
        self.api.contract["integration_manifests"]["OD-PROOF-FIXTURE"]["paths"].pop();self.reject("branch_reuse",self.bind,history=[{"merged_at":"2026-11-29T10:00:00Z"}])
    def test_T49_writer(self):
        self.delta["entries"][0]["path"]="docs/foreign.md";self.reject("writer_scope_mismatch",self.bind)
    def test_T50_truncated_tree(self):
        self.api.rows["/git/trees/"+self.api.ht+"?recursive=1"]["truncated"]=True;self.reject("incomplete_git_tree",premerge.bind_pull,self.api,self.api.event,self.api.base)
    def test_T51_300_ceiling(self):
        self.delta["total"]=301;self.reject("incomplete_diff",self.bind)
    def test_T52_full_mode(self):
        now=datetime.now(timezone.utc);pr=self.pr
        manifest={"pr":pr["number"],"base_ref":pr["base_ref"],"head_ref":pr["branch"],"base":pr["base"],"paths":[self.api.path]}
        base_readback={"repo":self.api.repo,"base":pr["base"],"tested_tree":pr["tree"],"merge_tree":pr["tree"],"strict":True,"active_runs":0,"unresolved_threads":0,"retrieved_at":now.isoformat()}
        runs=[];checks=[]
        for i,(name,(workflow,event)) in enumerate(premerge.CHECKS.items(),1):
            runs.append({"id":i,"app_id":15368,"head_sha":pr["head"],"base_sha":pr["base"],"tested_tree":pr["tree"],"repo":self.api.repo,"pr":pr["number"],"workflow":workflow,"event":event,"attempt":1,"latest_attempt":1,"status":"completed","conclusion":"success","mode":"IMPACT","full_selected":name=="PR Safety CI"})
            checks.append({"name":name,"app_id":15368,"run_id":i,"head_sha":pr["head"],"attempt":1,"status":"completed","conclusion":"success"})
        self.reject("integration_full_selection",premerge.check_premerge,pr=pr,base_readback=base_readback,manifest=manifest,expected_manifest_digest=premerge.canonical(manifest),diff=self.delta,runs=runs,checks=checks,now=now)
    def test_T53_canceled(self):
        self.api.runs["PR Safety CI"]["conclusion"]="cancelled";self.reject("ci_not_success",self.ci)
    def test_T54_attempt(self):
        self.api.rows["/actions/runs/101"]["run_attempt"]=2;self.reject("stale_attempt",self.ci)
    def test_T55_head(self):
        self.api.runs["PR Safety CI"]["head_sha"]="f"*40;self.reject("run_identity",self.ci)
    def test_T56_delete(self):
        self.reject("unsupported_change:delete",premerge.exact_diff,{"docs/a.md":("100644","blob","a"*40)},{})
    def lock(self,**kw):
        path="infra/services/dev/ca-central-1/kms/.terraform.lock.hcl";blob="8ec623b3780c4dda5764511fa1d06aea96eba3c2"
        return premerge.qualified_lock_reuse(**({"path":path,"old_blob":None,"new_blob":blob,"approved_lock_blobs":[blob],"manifest_paths":[path]}|kw))
    def test_T57_known_lock(self):self.assertEqual(self.lock(),"EXACT_QUALIFIED_BYTES_ONLY")
    def test_T58_unknown_lock(self):self.reject("unknown_lock_bytes",self.lock,new_blob="f"*40)
    def test_T59_unregistered_lock(self):self.reject("lock_path_not_registered",self.lock,manifest_paths=[])
    def test_T60_removed_lock(self):self.reject("lock_removed_or_invalid",self.lock,new_blob=None)
    def test_T61_foreign_lock(self):self.reject("lock_path_not_registered",self.lock,path="kubernetes/images.lock.json",manifest_paths=["kubernetes/images.lock.json"])
    def test_T62_unknown_old_lock(self):self.reject("unqualified_old_lock",self.lock,old_blob="f"*40)
    def test_T63_traversal(self):self.delta["entries"][0]["path"]="docs/../scripts/ci/impact.py";self.reject("unsafe_delta",self.bind)
    def test_T64_symlink(self):self.delta["entries"][0]["mode"]="120000";self.reject("unsafe_delta",self.bind)
    def fragment(self):
        c=CatalogTests();c.setUp();c.verification["checks"][0]["step"]="integration_contracts";c.bind();return c
    def fragment_check(self,c):return validate_fragments(c.contract,c.documents,c.paths,["integration_contracts"],{"ci_policy"})
    def test_T65_registered_fragment(self):self.assertIn("S1",self.fragment_check(self.fragment())["registrations"])
    def test_T66_missing_registration(self):
        c=self.fragment();c.contract["registrations"]={}
        with self.assertRaisesRegex(CatalogError,"unknown_or_missing_fragment"):self.fragment_check(c)
    def test_T67_digest(self):
        c=self.fragment();c.documents["tests/verification.d/S1.json"]+=" "
        with self.assertRaisesRegex(CatalogError,"fragment_source_digest_mismatch"):self.fragment_check(c)
    def test_T68_step(self):
        c=self.fragment();c.verification["checks"][0]["step"]="foreign";c.bind()
        with self.assertRaisesRegex(CatalogError,"unknown_verification_step"):self.fragment_check(c)
    def test_T69_generated_trigger_matrix(self):
        import impact,pr_safety_workflow,safety_checks
        root=Path(__file__).resolve().parents[2];path=root/".github/workflows"
        self.assertEqual(pr_safety_workflow.generate(),(path/"pr-safety-ci.yml").read_text())
        for name in ("pr-safety-ci.yml","aws-emulator-contracts.yml"):
            on=safety_checks.triggers(impact.yaml.safe_load((path/name).read_text()));self.assertEqual(on["pull_request"]["branches"],["main","integration/**"])
        self.assertEqual(set(safety_checks.triggers(impact.yaml.safe_load((path/"terraform-offline-ci.yml").read_text()))),{"workflow_call","workflow_dispatch"})
    def test_T70_trusted_workflow_tamper(self):
        import safety_checks,impact
        root=Path(__file__).resolve().parents[2];text=(root/".github/workflows/integration-premerge.yml").read_text();mapping=impact.load_map(impact.Tree())
        self.assertEqual(safety_checks.check_workflow("integration-premerge.yml",text,mapping),[])
        for a,b in (("statuses: write","contents: write"),("actions: read","actions: write"),("checks: read","checks: write"),("integration-premerge-${{ github.event.pull_request.number }}","${{ github.workflow }}"),("pull_request.base.sha","pull_request.head.sha"),("python3 scripts/ci/integration_premerge.py","python3 untrusted.py")):
            self.assertIn("integration-premerge.yml:trusted-publisher-exact-contract",safety_checks.check_workflow("integration-premerge.yml",text.replace(a,b),mapping))
    def base_case(self,ref,foreign=False):
        from integration_evidence import comparison_base
        base,head,merge="a"*40,"b"*40,"c"*40;repo="fixture/portfolio"
        payload={"pull_request":{"base":{"ref":ref,"sha":base,"repo":{"full_name":repo}},"head":{"sha":head,"repo":{"full_name":"foreign/portfolio" if foreign else repo}}}}
        with tempfile.TemporaryDirectory() as folder:
            file=Path(folder)/"event.json";file.write_text(json.dumps(payload))
            env={"GITHUB_EVENT_NAME":"pull_request","GITHUB_EVENT_PATH":str(file),"GITHUB_SHA":merge,"GITHUB_REPOSITORY":repo}
            def git(args,**kw):
                rows={("rev-parse","HEAD"):merge,("rev-list","--parents","-n","1","HEAD"):f"{merge} {base} {head}"}
                return SimpleNamespace(stdout=rows[tuple(args[1:])]+"\n")
            with patch.dict(os.environ,env,clear=True),patch("subprocess.run",side_effect=git):return comparison_base(Path(folder))
    def test_T71_exact_integration_base(self):
        for ref in ("integration/proof-01","integration/step3","integration/step3-v3"):self.assertEqual(self.base_case(ref),"a"*40)
    def test_T72_other_or_foreign_base(self):
        with self.assertRaisesRegex(EvidenceError,"closure_pr_base_mismatch"):self.base_case("integration/other")
        with self.assertRaisesRegex(EvidenceError,"closure_pr_base_mismatch"):self.base_case("integration/step3-v2")
        with self.assertRaisesRegex(EvidenceError,"closure_foreign_repository"):self.base_case("integration/step3",True)
    def test_T73_full_required_rejected(self):
        import impact
        with self.assertRaisesRegex(impact.ImpactError,"integration_full_required"):impact.integration_selection_gate("integration/step3","impl/int-00",None,[],{"full_ci_required":True})
    def test_T74_integration_step_reachable(self):
        import impact
        from main_fu_registry import all_paths
        if not (all_paths() & impact.Tree().fileset):
            a=impact.Analysis(impact.Tree());self.assertGreater(a.coverage(),0)
            for path in ("infra/modules/context/main.tf","infra/catalog/dependencies.json","docs/step3/pr-c/C1/test_contract.py","tests/verification.d/C1.json","scripts/ci/integration_catalog.py"):
                self.assertIn("integration_contracts",a.map_file(path)[0])
            return
        with self.assertRaisesRegex(impact.ImpactError, "unregistered_fragment_before_trusted_catalog"):
            impact.Analysis(impact.Tree())
        current, base = registered_impact_inputs(cover_candidate=True)
        with registered_impact_fixture(cover_candidate=True):
            a = impact.Analysis(current, base, main_proposal=("a" * 40, "b" * 40))
        stable = historical_runner_fixture(self, impact, REVIEWED_MAIN)
        self.assertGreater(impact.Analysis(stable, stable).coverage(), 0)
        self.assertIn("integration_contracts", a.map_file("tests/verification.d/A3.json")[0])
        for path in ("infra/modules/context/main.tf","infra/catalog/dependencies.json","docs/step3/pr-c/C1/test_contract.py","tests/verification.d/C1.json","scripts/ci/integration_catalog.py"):
            self.assertIn("integration_contracts",a.map_file(path)[0])
    def test_T75_not_registered(self):
        from integration_catalog import contract_target
        with self.assertRaisesRegex(CatalogError,"NOT_REGISTERED"):contract_target({},["docs/step3/pr-c/C1/test_contract.py"])
    def test_T76_main_regression(self):
        import impact
        # Map/selection regression: each side is analysed against its own content,
        # so a later approved change to a probed file cannot masquerade as a
        # selection regression (no dependency on the fixed tree's file bytes).
        old=historical_runner_fixture(self, impact, "947ef4090332deb6f05cfc8ba52d3aa222723e1b");cur=impact.Tree()
        # OD-CI-CONS-01 schema projection: the fixed tree predates steps.full_mode. The strict
        # current validator still refuses it unprojected; only storage_after_modules (full_only
        # there, never selectable) moves, so selection inputs are unchanged and compared below.
        with self.assertRaisesRegex(impact.ImpactError,"full_mode_shape"):impact.Analysis(old,old)
        legacy=json.loads(old.read("scripts/ci/impact_map.json"));steps=legacy["steps"]
        self.assertNotIn("full_mode",steps);self.assertNotIn("storage_after_modules",steps["selectable"])
        steps["full_mode"]={"storage_after_modules":steps["full_only"].pop("storage_after_modules")}
        old=old.with_files({"scripts/ci/impact_map.json":json.dumps(legacy)})
        a = impact.Analysis(old, old)
        from main_fu_registry import all_paths
        # Integration contracts bind the F38 source inventory through the GUARD
        # pin. The independently protected A2 delta excludes emulator changes.
        expanded = {"account_policies", "iam", "reference", "lambda_workload", "integration_contracts",
                    "emulator_contracts_ledger_tests"}
        additional_by_path = {
            # The release tools of kubernetes_runtime load the handoff binder, which imports integration_catalog.
            "infra/modules/vpc/main.tf": {"integration_contracts", "emulator_contracts_ledger_tests", "kubernetes_runtime"},
            "infra/services/dev/ca-central-1/registry/main.tf": expanded,
            "scripts/local-workflow/preflight.py": expanded,
        }
        if not (all_paths() & cur.fileset):
            b = impact.Analysis(cur, cur)
            for path in ("README.md","infra/modules/vpc/main.tf","infra/services/dev/ca-central-1/registry/main.tf","scripts/local-workflow/preflight.py"):
                x=a.select([("M",path)]);y=b.select([("M",path)])
                for key in ("full_ci_required", "high_risk"):
                    self.assertEqual(x[key], y[key], (path, key))
                self.assertEqual(set(y["selected"]), set(x["selected"]) | additional_by_path.get(path, set()), path)
            # Guard-change detection stays content-sensitive on the current map:
            # a synthetic real-operation line is detected; a benign line is not.
            guard="scripts/local-workflow/preflight.py";text=cur.read(guard)
            hit=impact.Analysis(cur.with_files({guard:text+"\nTOOL = \"terraform\"\n"}),cur).select([("M",guard)])
            self.assertIn("real-operation-guard-change",hit["high_risk"]);self.assertTrue(hit["full_ci_required"])
            quiet=impact.Analysis(cur.with_files({guard:text+"\n# benign comment\n"}),cur).select([("M",guard)])
            self.assertNotIn("real-operation-guard-change",quiet["high_risk"])
            self.assertEqual(quiet["high_risk"],y["high_risk"])
            return
        cur, protected = registered_impact_inputs()
        proposal = ("a" * 40, "b" * 40)
        with registered_impact_fixture():
            b = impact.Analysis(cur, protected, main_proposal=proposal)
        stable = historical_runner_fixture(self, impact, REVIEWED_MAIN)
        readback = impact.Analysis(stable, stable)
        for path in ("README.md","infra/modules/vpc/main.tf","infra/services/dev/ca-central-1/registry/main.tf","scripts/local-workflow/preflight.py"):
            x = a.select([("M", path)])
            protected_result = readback.select([("M", path)])
            y = b.select([("M", path)])
            for key in ("selected", "full_ci_required", "high_risk"):
                self.assertEqual(x[key], protected_result[key], (path, key))
            self.assertEqual(y["full_ci_required"], protected_result["full_ci_required"], path)
            expected_risk = protected_result["high_risk"].copy()
            if path == "scripts/local-workflow/preflight.py":
                expected_risk["real-operation-guard-change"] = [path]
            if path == "infra/modules/vpc/main.tf":  # this file differs from the reviewed main
                expected_risk["security-sensitive-terraform-change"] = [path]
            self.assertEqual(y["high_risk"], expected_risk, path)
            self.assertEqual(set(protected_result["selected"]) - set(y["selected"]), set(), path)
            # The status and apply suites left kubernetes_runtime_plan for a step of their own.
            split = {"kubernetes_runtime_apply"} if "kubernetes_runtime_plan" in protected_result["selected"] else set()
            self.assertEqual(set(y["selected"]) - set(protected_result["selected"]),
                             additional_by_path.get(path, set()) | split, path)
        # Guard-change detection stays content-sensitive on the current map:
        # a synthetic real-operation line is detected; a benign line is not.
        guard="scripts/local-workflow/preflight.py";text=cur.read(guard)
        with registered_impact_fixture():
            hit = impact.Analysis(cur.with_files({guard:text+"\nTOOL = \"terraform\"\n"}), cur,
                                  main_proposal=proposal).select([("M",guard)])
        self.assertIn("real-operation-guard-change",hit["high_risk"]);self.assertTrue(hit["full_ci_required"])
        with registered_impact_fixture():
            quiet = impact.Analysis(cur.with_files({guard:text+"\n# benign comment\n"}), cur,
                                    main_proposal=proposal).select([("M",guard)])
        self.assertNotIn("real-operation-guard-change",quiet["high_risk"])
        self.assertEqual(quiet["high_risk"], protected_result["high_risk"])
    def test_T77_forged_status_origin(self):
        s={"id":1,"context":premerge.CONTEXT,"creator":{"login":"github-actions[bot]"},"target_url":"https://github.com/fixture/portfolio/actions/runs/901/attempts/1"};self.api.statuses=[s]
        route="/actions/runs/901/attempts/1"
        source={"id":901,"run_attempt":1,"path":premerge.TRUSTED_PATH,"event":"pull_request_target","head_sha":self.api.head,"head_branch":self.api.branch,"repository":{"id":123},"pull_requests":[]}
        self.api.rows[route]=source
        for prs in ([], [{"number":7}]):
            with self.subTest(pull_requests=prs):
                source["pull_requests"]=prs
                self.assertTrue(premerge.verify_status_history(self.api,self.pr,901,1))
        for key,value in (("head_sha",self.api.base),("head_branch","impl/other"),("pull_requests",[{"number":8}])):
            with self.subTest(field=key):
                self.api.rows[route]={**source,key:value}
                self.reject("wrong_status_origin",premerge.verify_status_history,self.api,self.pr,901,1)
        self.api.rows[route]=source
        self.assertTrue(premerge.verify_status_history(self.api,self.pr,901,1))
        self.assertTrue(premerge.verify_status_history(self.api,self.pr,902,1))
        with tempfile.TemporaryFile(mode="w+", encoding="utf-8") as summary:
            publisher=premerge.GitHub(self.api.repo,"fixture-token",summary)
            receipt={"id":73,"created_at":"2026-11-29T10:01:00Z"}
            with patch.object(publisher,"request",return_value=receipt) as post:
                self.assertEqual(publisher.status(self.pr["head"],"success",902,1),receipt)
                post.assert_called_once_with("/statuses/"+self.pr["head"],{"context":premerge.CONTEXT,"state":"success","target_url":"https://github.com/fixture/portfolio/actions/runs/902/attempts/1","description":"Trusted exact-HEAD premerge success"})
            summary.seek(0)
            self.assertEqual(json.loads(summary.read()),{"status_id":73,"created_at":receipt["created_at"],"head":self.pr["head"],"state":"success","context":premerge.CONTEXT,"target_url":"https://github.com/fixture/portfolio/actions/runs/902/attempts/1","run":902,"attempt":1})
            with patch.object(publisher,"request",return_value={"id":0,"created_at":receipt["created_at"]}):
                self.reject("invalid_status_receipt",publisher.status,self.pr["head"],"success",902,1)
        self.api.checks["PR Safety CI"][0]["details_url"]="https://example.com/fake"
        self.reject("check_identity_or_outcome",self.ci)
        self.api.rows["/actions/runs/901/attempts/1"]["path"]=".github/workflows/fake.yml";self.reject("wrong_status_origin",premerge.verify_status_history,self.api,self.pr,901,1)
        s["target_url"]="https://example.com/fake";self.reject("wrong_status_url",premerge.verify_status_history,self.api,self.pr,901,1)


class FullRouteTests(unittest.TestCase):
    """T78–T91: append-only route and raw GitHub receipt contracts."""
    def setUp(self):
        import integration_full_route as fr
        self.fr = fr
        self.repo = 'fixture/portfolio'
        self.base, self.head, self.merge, self.tree = (x * 40 for x in 'abcd')
        self.path = 'infra/modules/context/main.tf'
        self.pr = {'number':7, 'base_ref':fr.SUCCESSOR, 'branch':'impl/int-00', 'base':self.base,
                   'head':self.head, 'merge':self.merge, 'tree':self.tree, 'parents':[self.base,self.head],
                   'head_repo':self.repo, 'base_repo':self.repo, 'repo_id':123}
        self.manifest = {'base_ref':fr.SUCCESSOR, 'head_ref':'impl/int-00', 'one_shot':True,'paths':[self.path]}
        self.contract = {'integration_manifests':{'OD-INT00':self.manifest}, 'integration_full_routes':{'OD-INT00':'FULL_REQUIRED'}}
        run = {'id':901,'run_attempt':1,'check_suite_id':902,'path':fr.WRAPPER,'event':'pull_request',
               'head_sha':self.head,'head_branch':'impl/int-00','repository':{'id':123},'head_repository':{'id':123},
               'created_at':'2026-11-30T00:00:00Z','status':'completed','conclusion':'success',
               'pull_requests':[{'number':7,'head':{'sha':self.head},'base':{'sha':self.base}}],
               'referenced_workflows':[{'path':self.repo+'/'+fr.BODY+'@refs/pull/7/merge','sha':self.merge,'ref':'refs/pull/7/merge'}]}
        self.receipt = {'pr':self.pr,'repository':self.repo,'mode':'FULL','latest':copy.deepcopy(run),
                        'current':copy.deepcopy(run),'attempt_record':copy.deepcopy(run),
                        'other_run_ids':{100,101},'jobs':[],'checks_by_name':{}}
        for n,name in enumerate((fr.PLAN_JOB,fr.FULL_JOB), 903):
            self.receipt['jobs'].append({'id':n,'name':name,'run_id':901,'run_attempt':1,'head_sha':self.head,
                'status':'completed','conclusion':'success','check_run_url':f'https://api.github.com/repos/{self.repo}/check-runs/{n}'})
            self.receipt['checks_by_name'][name] = [{'id':n,'name':name,'app':{'id':15368},'check_suite':{'id':902},
                'head_sha':self.head,'status':'completed','conclusion':'success','details_url':f'https://github.com/{self.repo}/actions/runs/901/job/{n}'}]

    def reject(self, why, candidate):
        with self.assertRaisesRegex(self.fr.RouteError, why):
            self.fr.verify_wrapper_readback(**candidate)

    def test_T78_full_mode_registered(self):
        self.assertEqual(self.fr.route_mode(self.contract,'OD-INT00',self.fr.SUCCESSOR),'FULL')
        self.assertTrue(self.fr.enforce_risk('FULL',False))
        self.assertTrue(self.fr.enforce_risk('FULL',True))

    def test_T79_invalid_route_catalog(self):
        for routes in ({'OD-OTHER':'FULL_REQUIRED'}, {'OD-INT00':True}, {'OD-INT00':'IMPACT'}):
            with self.subTest(routes=routes), self.assertRaisesRegex(self.fr.RouteError,'invalid_full_route'):
                self.fr.route_mode({**self.contract,'integration_full_routes':routes},'OD-INT00',self.fr.SUCCESSOR)
        with self.assertRaisesRegex(self.fr.RouteError,'route_manifest_mismatch'):
            self.fr.route_mode(self.contract,'OD-INT00','integration/proof-01')

    def test_T80_light_refuses_high_risk(self):
        mode = self.fr.route_mode({**self.contract,'integration_full_routes':{}},'OD-INT00',self.fr.SUCCESSOR)
        self.assertFalse(self.fr.enforce_risk(mode,False))
        with self.assertRaisesRegex(self.fr.RouteError,'integration_full_required'):
            self.fr.enforce_risk(mode,True)

    def test_T81_impact_base_route(self):
        import impact
        tree = SimpleNamespace(fileset={'scripts/ci/integration_contract.json'},read=lambda _:json.dumps(self.contract))
        for risk in (False,True):
            report={'full_ci_required':risk}
            impact.integration_selection_gate(self.fr.SUCCESSOR,'impl/int-00',tree,[('A',self.path)],report)
            self.assertEqual(report['integration_mode'],'FULL')
            self.assertTrue(report['full_ci_required'])
            self.assertFalse(report['owner_dispatch_required'])
        with self.assertRaisesRegex(impact.ImpactError,'integration_writer_scope'):
            impact.integration_selection_gate(self.fr.SUCCESSOR,'impl/int-00',tree,[],{'full_ci_required':False})

    def test_T82_full_raw_receipt(self):
        row=self.fr.verify_wrapper_readback(**self.receipt)
        self.assertEqual(row['called_workflow_sha'],self.merge)
        self.assertEqual(row['mode'],'FULL')
        self.assertEqual(len(row['jobs']),2)
        # The actual trusted adapter reads run, latest attempt, jobs and checks.
        from urllib.parse import urlsplit,parse_qs
        data=self.receipt
        class API:
            repo=self.repo
            def get(_,path):
                u=urlsplit(path); q=parse_qs(u.query)
                if u.path.startswith('/actions/workflows/'):
                    return {'total_count':1,'workflow_runs':[copy.deepcopy(data['latest'])]}
                if u.path=='/actions/runs/901': return copy.deepcopy(data['current'])
                if u.path=='/actions/runs/901/attempts/1': return copy.deepcopy(data['attempt_record'])
                if u.path=='/actions/runs/901/attempts/1/jobs': return {'total_count':2,'jobs':copy.deepcopy(data['jobs'])}
                if u.path.endswith('/check-runs'):
                    rows=copy.deepcopy(data['checks_by_name'][q['check_name'][0]])
                    return {'total_count':len(rows),'check_runs':rows}
                raise AssertionError(path)
        self.assertEqual(premerge.latest_wrapper_readback(API(),self.pr,'FULL',{100,101}),row)
        # The production aggregator must require the independent wrapper AND
        # all PR Safety Full jobs, not just the two legacy aggregate checks.
        receipts = self.safety_receipts()
        with patch.object(premerge,'latest_ci_run',side_effect=lambda api,pr,name,path:copy.deepcopy(receipts[name])) as latest, patch.object(premerge,'latest_wrapper_readback',return_value=row) as wrapper:
            result=premerge.required_route_runs(API(),self.pr,{'mode':'FULL'})
            self.assertEqual(result[2],row)
            self.assertEqual(result[0]['full_shards'],[receipts[name] for name in ('PR Safety plan','PR Safety contracts','PR Safety Terraform','PR Safety Runtime','PR Safety Runtime Apply','PR Safety Registry')])
            self.assertEqual({call.args[2] for call in latest.call_args_list},set(receipts))
            wrapper.assert_called_once_with(unittest.mock.ANY,self.pr,'FULL',{100,101})

    def safety_receipts(self):
        names=('PR Safety CI','static-contracts','PR Safety plan','PR Safety contracts','PR Safety Terraform','PR Safety Runtime','PR Safety Runtime Apply','PR Safety Registry')
        return {name:{'run':101 if name=='static-contracts' else 100,'attempt':1,'job':200+i,'check':200+i, 'job_names':[n for n in names if n!='static-contracts'],
                      'suite':301 if name=='static-contracts' else 300,'app':15368,
                      'workflow':premerge.CHECKS['static-contracts' if name=='static-contracts' else 'PR Safety CI'][0],
                      'head':self.head,'current_base':self.base,'tree':self.tree,'pr':7,'merge':'f'*40} for i,name in enumerate(names)}

    def test_T83_wrong_subject(self):
        for field,value in (('head_sha','e'*40),('event','workflow_dispatch'),('head_branch','impl/other')):
            with self.subTest(field=field):
                r=copy.deepcopy(self.receipt);r['current'][field]=value;self.reject('full_run_identity',r)
        r=copy.deepcopy(self.receipt);r['attempt_record']['pull_requests'][0]['base']['sha']='e'*40;self.reject('full_pr_identity',r)
        r=copy.deepcopy(self.receipt);r['pr']['parents']=[self.head,self.base];self.reject('full_route_identity',r)

    def test_T84_full_must_execute(self):
        for outcome in ('skipped','failure','cancelled'):
            with self.subTest(outcome=outcome):
                r=copy.deepcopy(self.receipt);r['jobs'][1]['conclusion']=outcome;self.reject('full_job_not_expected_outcome',r)
        r=copy.deepcopy(self.receipt);r['jobs'].pop();self.reject('full_job_inventory',r)
        r=copy.deepcopy(self.receipt);r['jobs'][1]['id']=r['jobs'][0]['id'];self.reject('full_job_inventory',r)
        # A stale, missing or skipped shard cannot be hidden by the aggregate.
        receipts=self.safety_receipts()
        receipts['PR Safety Terraform']['attempt']=2
        with patch.object(premerge,'latest_ci_run',side_effect=lambda api,pr,name,path:copy.deepcopy(receipts[name])), patch.object(premerge,'latest_wrapper_readback') as wrapper:
            with self.assertRaisesRegex(premerge.Refusal,'full_pr_safety_shard_identity'):
                premerge.required_route_runs(None,self.pr,{'mode':'FULL'})
            wrapper.assert_not_called()
        receipts['PR Safety Terraform']['attempt']=1
        def failed_shard(api,pr,name,path):
            if name=='PR Safety Terraform':raise premerge.Refusal('job_identity_or_outcome')
            return copy.deepcopy(receipts[name])
        with patch.object(premerge,'latest_ci_run',side_effect=failed_shard), patch.object(premerge,'latest_wrapper_readback') as wrapper:
            with self.assertRaisesRegex(premerge.Refusal,'job_identity_or_outcome'):
                premerge.required_route_runs(None,self.pr,{'mode':'FULL'})
            wrapper.assert_not_called()
        with patch.object(premerge,'latest_ci_run',side_effect=lambda api,pr,name,path:copy.deepcopy(receipts[name])), patch.object(premerge,'latest_wrapper_readback',side_effect=premerge.NotReady('full_route_run_not_created')):
            with self.assertRaisesRegex(premerge.NotReady,'full_route_run_not_created'):
                premerge.required_route_runs(None,self.pr,{'mode':'FULL'})

    def test_T85_foreign_check(self):
        for field, value in (('app',{'id':42}),('check_suite',{'id':1})):
            with self.subTest(field=field):
                r=copy.deepcopy(self.receipt);r['checks_by_name'][self.fr.FULL_JOB][0][field]=value;self.reject('full_foreign_check',r)
        r=copy.deepcopy(self.receipt);r['checks_by_name'][self.fr.FULL_JOB][0]['conclusion']='failure';self.reject('full_check_identity_or_outcome',r)

    def test_T86_stale_attempt_and_duplicate_run(self):
        r=copy.deepcopy(self.receipt);r['current']['run_attempt']=2;self.reject('full_stale_attempt',r)
        r=copy.deepcopy(self.receipt);r['jobs'][1]['run_attempt']=2;self.reject('full_job_identity',r)
        r=copy.deepcopy(self.receipt);r['other_run_ids'].add(901);self.reject('full_run_identity',r)

    def test_T87_wrong_reusable_workflow(self):
        for key,value in (('sha',self.head),('path',self.repo+'/.github/workflows/other.yml@refs/pull/7/merge'),('ref','refs/heads/main')):
            with self.subTest(key=key):
                r=copy.deepcopy(self.receipt);r['attempt_record']['referenced_workflows'][0][key]=value;self.reject('full_reference_identity',r)
        r=copy.deepcopy(self.receipt);r['attempt_record']['referenced_workflows']=[];self.reject('full_reference_inventory',r)

    def test_T88_light_requires_skip(self):
        r=copy.deepcopy(self.receipt);r['mode']='IMPACT';self.reject('full_job_not_expected_outcome',r)
        r['jobs'][1]['conclusion']='skipped';r['checks_by_name'][self.fr.FULL_JOB][0]['conclusion']='skipped'
        r['attempt_record']['referenced_workflows']=[]
        self.assertEqual(self.fr.verify_wrapper_readback(**r)['mode'],'IMPACT')
        r['attempt_record']['pull_requests']=[];self.reject('full_route_pr_unbound',r)

    def test_T89_wrapper_workflow_tamper(self):
        import impact,safety_checks
        root=Path(__file__).resolve().parents[2]
        source=(root/self.fr.WRAPPER).read_text();mapping=impact.load_map(impact.Tree())
        name=self.fr.WRAPPER.rsplit('/',1)[1]
        self.assertEqual(safety_checks.check_workflow(name,source,mapping),[])
        for old,new in (('contents: read','contents: write'),('cancel-in-progress: false','cancel-in-progress: true'),
                        ('./.github/workflows/terraform-offline-ci.yml','./.github/workflows/other.yml'),
                        ("needs.plan.outputs.full == 'true'","always()"),('integration/step3-v3','integration/**')):
            self.assertIn(name+':full-route-exact-contract',safety_checks.check_workflow(name,source.replace(old,new),mapping))

    def caller(self):
        ref='refs/pull/7/merge'
        pr={'number':7,'base':{'ref':self.fr.SUCCESSOR,'repo':{'full_name':self.repo}},'head':{'repo':{'full_name':self.repo}}}
        env={'GITHUB_WORKFLOW_REF':self.repo+'/'+self.fr.WRAPPER+'@'+ref,
             'FULL_JOB_WORKFLOW_REF':self.repo+'/'+self.fr.BODY+'@'+ref,
             'FULL_JOB_WORKFLOW_SHA':self.merge,'FULL_JOB_WORKFLOW_REPOSITORY':self.repo}
        return env,pr

    def test_T90_caller_refusals(self):
        env,pr=self.caller()
        for key,value in (('GITHUB_WORKFLOW_REF','other'),('FULL_JOB_WORKFLOW_SHA',self.head),('FULL_JOB_WORKFLOW_REF','other')):
            with self.subTest(key=key),self.assertRaises(self.fr.RouteError):
                self.fr.validate_caller({**env,key:value},pr,self.merge,self.repo)
        with self.assertRaisesRegex(self.fr.RouteError,'full_wrong_direct_caller'):
            self.fr.validate_direct_caller({**env,'GITHUB_REPOSITORY':self.repo})

    def test_T91_caller_exact(self):
        env,pr=self.caller()
        self.fr.validate_caller(env,pr,self.merge,self.repo)
        self.fr.validate_direct_caller({'GITHUB_REPOSITORY':self.repo,'GITHUB_WORKFLOW_REF':self.repo+'/'+self.fr.BODY+'@refs/pull/7/merge'})



class RegDesignTests(unittest.TestCase):
    def setUp(self):
        from integration_catalog import sha256_text
        self.fu = "C1"
        self.code = "docs/step3/pr-c/C1/draft_network_contract.py"
        self.paths = [self.code, "tests/verification.d/C1.json", "tests/expected-counts.d/C1.json"]
        self.identities = {p: {"mode":"100644", "blob":str(i+1)*40,"sha256":str(i+1)*64} for i,p in enumerate(self.paths)}
        self.record = {"version":1,"decision":"OD-TEST-ONLY", "identities":self.identities,
                       "test_ids":["Draft.test_C1_D01_example"], "registration":{"source_revision":"a"*40,"approval_ref":"AP-TEST-ONLY", "verification_sha256":"2"*64,"counts_sha256":"3"*64,"paths":[self.code],"roots":["network"]}}
        self.contract = {"fu_roots":{"C1":["network"]},"fu_revisions":{"C1":{"current":self.record,"previous":None}}, "integration_manifests":{"OD-TEST-ONLY":{"one_shot":True,"base_ref":"integration/step3-v4","head_ref":"fixture/c1","paths":self.paths}},"exact_manifest_blobs":{"OD-TEST-ONLY":{p:i["blob"] for p,i in self.identities.items()}}}
    def transition(self, before, after):
        from integration_catalog import revision_transition
        return revision_transition(self.contract,before,after)
    def test_T92_pending(self):
        self.assertEqual(self.transition({},{}),({},None))
    def test_T93_exact_add(self):
        self.assertEqual(self.transition({},self.identities)[1],"C1")
    def test_T94_active(self):
        self.assertEqual(self.transition(self.identities,self.identities)[1],None)
    def test_T95_partial(self):
        with self.assertRaisesRegex(CatalogError,"partial"):
            self.transition({}, {self.code:self.identities[self.code]})
    def test_T96_drifted_base(self):
        with self.assertRaisesRegex(CatalogError,"drifted_base"):
            self.transition({self.code:self.identities[self.code]},self.identities)
    def test_T97_active_delete(self):
        with self.assertRaisesRegex(CatalogError,"active_changed"):
            self.transition(self.identities,{})
    def test_T98_unapproved(self):
        self.contract["integration_manifests"]={}
        with self.assertRaisesRegex(CatalogError,"authorization_manifest"):
            self.transition({},self.identities)
    def test_T99_wrong_blob_binding(self):
        self.contract["exact_manifest_blobs"]={}
        with self.assertRaisesRegex(CatalogError,"authorization_blobs"):
            self.transition({},self.identities)
    def test_T100_unknown_path(self):
        with self.assertRaisesRegex(CatalogError,"unknown_identity"):
            self.transition({}, {"other":self.identities[self.code]})
    def test_T101_v4_route(self):
        from integration_full_route import route_mode
        self.contract["integration_full_routes"]={"OD-TEST-ONLY":"FULL_REQUIRED"}
        self.assertEqual(route_mode(self.contract,"OD-TEST-ONLY","integration/step3-v4"),"FULL")
    def test_T102_v4_base(self):
        from integration_premerge import BASES
        self.assertIn("integration/step3-v4",BASES)
        self.assertNotIn("integration/step3-v5",BASES)
    def test_T103_wrong_mode(self):
        self.identities[self.code]["mode"]="120000"
        with self.assertRaisesRegex(CatalogError,"fu_identity"):
            self.transition({},self.identities)
    def test_T104_version_gap(self):
        self.record["version"]=2
        with self.assertRaisesRegex(CatalogError,"initial_version"):
            self.transition({},self.identities)
    def test_T105_replacement(self):
        import copy
        old=copy.deepcopy(self.record)
        old["decision"]="OD-PREVIOUS"
        old["registration"]["approval_ref"]="AP-PREVIOUS"
        old["identities"]={p:{"mode":"100644","blob":"f"*40,"sha256":"e"*64} for p in self.paths}
        old["registration"].update(verification_sha256="e"*64,counts_sha256="e"*64)
        self.record["version"]=2
        self.contract["fu_revisions"]["C1"]["previous"]=old
        self.assertEqual(self.transition(old["identities"],self.identities)[1],"C1")


    def v4_binding(self, pin=None):
        api = CIFixAPI()
        pr, delta = premerge.bind_pull(api, api.event, api.base)
        pr["base_ref"] = "integration/step3-v4"
        key = "OD-PROOF-FIXTURE"
        api.contract["integration_manifests"][key]["base_ref"] = pr["base_ref"]
        if pin is not None:
            api.contract["exact_manifest_blobs"] = {key:{api.path:pin}}
        return premerge.bind_template(api.contract, pr=pr, delta=delta, current_base=api.base, expected_repo=api.repo, history=[])
    def test_T106_v4_pin_required(self):
        with self.assertRaisesRegex(premerge.Refusal,"v4_manifest_blob_pin_missing"):
            self.v4_binding()
    def test_T107_v4_pin_mismatch(self):
        with self.assertRaisesRegex(premerge.Refusal,"exact_manifest_blob_mismatch"):
            self.v4_binding("e"*40)
    def test_T108_v4_exact_pin(self):
        self.assertEqual(self.v4_binding("f"*40)["mode"],"IMPACT")
    def test_T109_no_implicit_fu_activation(self):
        from integration_catalog import contract_target
        with self.assertRaisesRegex(CatalogError,"NOT_REGISTERED"):
            contract_target({"fu_revisions":{}},self.paths)


class RegRemediationTests(unittest.TestCase):
    # Inherit fixture setup only, not the old test methods (fixed IDs).
    def setUp(self):
        RegDesignTests.setUp(self)
        import copy
        self.other=copy.deepcopy(self.record)
        self.other['decision']='OD-S2-TEST'
        self.other['registration']['approval_ref']='AP-S2-TEST'
        self.other['registration']['roots']=['access']
        self.other['registration']['paths']=['docs/step3/pr-s/S2/draft_access_contract.py']
        self.other['identities']={p.replace('/pr-c/C1/draft_network_contract.py','/pr-s/S2/draft_access_contract.py').replace('/C1.json','/S2.json'):i for p,i in self.other['identities'].items()}
        self.other['test_ids']=['Draft.test_S2_D01_example']
        self.contract['fu_roots']['S2']=['access']
        self.contract['fu_revisions']['S2']={'current':self.other,'previous':None}
        self.contract['integration_manifests']['OD-S2-TEST']={'one_shot':True,'base_ref':'integration/step3-v4','head_ref':'fixture/s2','paths':list(self.other['identities'])}
        self.contract['exact_manifest_blobs']['OD-S2-TEST']={p:i['blob'] for p,i in self.other['identities'].items()}
        self.contract['fu_activation']={'decision_id':'OD-HO-06-TEST','plan_sha256':'f'*64,'anchor_path':'docs/evidence/test.json','evidence_path':'M1/TEST/decision.json','projection_id':'OD-INT00-TEST','source_ref':'main','base_ref':'integration/step3-v4'}
        self.contract['exact_manifest_blobs']['OD-INT00-TEST']={'infra/catalog/example.json':'f'*40}
        self.initial_tree={'infra/catalog/example.json':('100644','blob','f'*40)}
        self.initial={'sha':'b'*40,'tree':{'sha':'c'*40},'parents':[{'sha':'d'*40}]}
        self.now=datetime(2026,12,1,12,tzinfo=timezone.utc)
        self.record_doc={'schema':1,'decision_id':'OD-HO-06-TEST','status':'ISSUED','plan_sha256':'f'*64,'base_ref':'integration/step3-v4','v4_head':'b'*40,'v4_tree':'c'*40,'reg_main':'d'*40,'reg_main_tree':'e'*40,'issued_at':'2026-12-01T10:00:00+00:00','valid_until':'2026-12-01T14:00:00+00:00','fu_revisions':{fu:row['current'] for fu,row in self.contract['fu_revisions'].items()}}
    def transition(self, before, after):
        return RegDesignTests.transition(self,before,after)
    def activate(self, *, mutate=None, anchor_mutate=None, base=None, target='C1', now=None):
        from integration_catalog import validate_fu_release
        import copy
        record=copy.deepcopy(self.record_doc)
        if mutate: mutate(record)
        raw=json.dumps(record)
        anchor={'schema':1,'decision_id':'OD-HO-06-TEST','evidence_commit':'a'*40,'evidence_sha256':sha256_text(raw),'evidence_path':'M1/TEST/decision.json'}
        if anchor_mutate: anchor_mutate(anchor)
        return validate_fu_release(self.contract,target,anchor,raw,base_tree=self.initial_tree if base is None else base,initial_tree=self.initial_tree,reg_tree={},initial_commit=self.initial,now=now or self.now)
    def test_T110_multi_fu(self):
        with self.assertRaisesRegex(CatalogError,'fu_exact_transition'):
            self.transition({}, {**self.identities,**self.other['identities']})
    def test_T111_shared_writer_defense(self):
        from unittest.mock import patch
        from integration_catalog import approved_revisions
        # Real revision_record path scope already prevents cross-FU sharing;
        # test the redundant shared-writer guard in isolation.
        with patch('integration_catalog.revision_record',return_value=self.identities):
            with self.assertRaisesRegex(CatalogError,'fu_shared_writer'):
                approved_revisions(self.contract)
    def test_T112_mixed_schema(self):
        from integration_catalog import base_fragments
        from types import SimpleNamespace
        self.contract.update(schema=1,registrations={'C1':{}})
        base=SimpleNamespace(fileset={'scripts/ci/integration_contract.json'},read=lambda p:json.dumps(self.contract))
        head=SimpleNamespace(files=[])
        with self.assertRaisesRegex(CatalogError,'fu_mixed_registration_schema'):
            base_fragments(base,head,{}, {})
    def test_T113_tree_byte_mismatch(self):
        from unittest.mock import patch
        from types import SimpleNamespace
        from integration_catalog import tree_identities
        t=SimpleNamespace(cwd=Path('/tmp'),rev='HEAD',fileset={self.code},read=lambda p:'different bytes')
        with patch('integration_evidence.git_tree',return_value={self.code:('100644','blob','a'*40)}):
            with self.assertRaisesRegex(CatalogError,'fu_tree_byte_mismatch'):
                tree_identities(t,{self.code})
    def test_T114_activation_exact(self):
        self.assertEqual(self.activate()['decision_id'],'OD-HO-06-TEST')
    def test_T115_activation_missing(self):
        from integration_catalog import release_anchor
        with self.assertRaisesRegex(CatalogError,'fu_release_anchor:fields'):
            release_anchor(self.contract,{})
    def test_T116_activation_expired(self):
        with self.assertRaisesRegex(CatalogError,'fu_release_time'):
            self.activate(now=self.now+timedelta(hours=3))
    def test_T117_activation_wrong_id(self):
        with self.assertRaisesRegex(CatalogError,'fu_release_identity'):
            self.activate(mutate=lambda d:d.update(decision_id='OD-OTHER'))
    def test_T118_activation_wrong_blob(self):
        with self.assertRaisesRegex(CatalogError,'fu_release_exact_scope'):
            self.activate(mutate=lambda d:d['fu_revisions']['C1']['identities'][self.code].update(blob='e'*40))
    def test_T119_activation_wrong_digest(self):
        with self.assertRaisesRegex(CatalogError,'fu_release_digest'):
            self.activate(anchor_mutate=lambda d:d.update(evidence_sha256='0'*64))
    def test_T120_activation_wrong_plan(self):
        with self.assertRaisesRegex(CatalogError,'fu_release_identity'):
            self.activate(mutate=lambda d:d.update(plan_sha256='0'*64))
    def test_T121_activation_wrong_v4(self):
        with self.assertRaisesRegex(CatalogError,'fu_release_v4_acceptance'):
            self.activate(mutate=lambda d:d.update(v4_tree='0'*40))
    def test_T122_activation_prior_fu_allowed(self):
        base={**self.initial_tree,**{p:('100644','blob',i['blob']) for p,i in self.other['identities'].items()}}
        self.assertEqual(self.activate(base=base)['v4_head'],'b'*40)
    def test_T123_activation_partial_prior(self):
        p,i=next(iter(self.other['identities'].items()))
        with self.assertRaisesRegex(CatalogError,'fu_release_partial_base'):
            self.activate(base={**self.initial_tree,p:('100644','blob',i['blob'])})
    def test_T124_activation_replay(self):
        with self.assertRaisesRegex(CatalogError,'fu_release_replay'):
            self.activate(base={**self.initial_tree,**{p:('100644','blob',i['blob']) for p,i in self.identities.items()}})
    def test_T125_activation_base_drift(self):
        with self.assertRaisesRegex(CatalogError,'fu_release_base_drift'):
            self.activate(base={**self.initial_tree,'other':('100644','blob','a'*40)})
    def test_T126_main_unprotected(self):
        class API:
            def get(self,path):
                self.path=path
                return {'name':'main','protected':False}
        with self.assertRaisesRegex(premerge.Refusal,'fu_release_main_not_protected'):
            premerge.trusted_fu_release(API(),self.contract,{'base_ref':'integration/step3-v4'},{'decision':'OD-TEST-ONLY'})
    def fixture(self, source, *, count=1, digest=None, symlink=False, ids=None):
        from integration_catalog import fixture_child
        with tempfile.TemporaryDirectory() as d:
            path=Path(d).resolve()/'fixture.py';path.write_text(source)
            if symlink:
                link=path.with_name('linked.py');link.symlink_to(path);path=link
            return fixture_child({'path':str(path),'sha256':digest or sha256_text(source),'count':count,'test_ids':ids or ['Draft.test_case']})
    def test_T127_runner_child_identity(self):
        with self.assertRaisesRegex(CatalogError,'fu_checkout_digest'):
            self.fixture('not executed',digest='0'*64)
    def test_T128_runner_child_symlink(self):
        with self.assertRaisesRegex(CatalogError,'fu_checkout_path'):
            self.fixture('not executed',symlink=True)
    def test_T129_runner_child_count(self):
        with self.assertRaisesRegex(CatalogError,'fu_test_inventory'):
            self.fixture('import unittest\nclass Draft(unittest.TestCase):\n def test_case(self): pass\n',count=2)
    def test_T130_runner_child_skip(self):
        with self.assertRaisesRegex(CatalogError,'fu_test_outcome'):
            self.fixture('import unittest\nclass Draft(unittest.TestCase):\n def test_case(self): self.skipTest("fixture")\n')
    def test_T131_runner_child_fail(self):
        with self.assertRaisesRegex(CatalogError,'fu_test_outcome'):
            self.fixture('import unittest\nclass Draft(unittest.TestCase):\n def test_case(self): self.fail("fixture")\n')
    def test_T132_runner_child_wrong_id(self):
        with self.assertRaisesRegex(CatalogError,'fu_test_inventory'):
            self.fixture('import unittest\nclass Draft(unittest.TestCase):\n def test_case(self): pass\n',ids=['Draft.test_other'])
    def test_T133_runner_child_positive(self):
        self.assertEqual(self.fixture('import unittest\nclass Draft(unittest.TestCase):\n def test_case(self): pass\n'),1)
    def test_T134_projection_registered(self):
        c=strict_json((Path(__file__).parent/'integration_contract.json').read_text())
        cfg=c['fu_activation'];k=cfg['projection_id'];m=c['integration_manifests'][k]
        self.assertEqual(m['base_ref'],'integration/step3-v4')
        self.assertEqual(len(m['paths']),14)
        self.assertEqual(set(m['paths']),set(c['exact_manifest_blobs'][k]))
        from integration_full_route import route_mode
        self.assertEqual(route_mode(c,k,m['base_ref']),'FULL')
    def test_T135_activation_revoked(self):
        with self.assertRaisesRegex(CatalogError,'fu_release_identity'):
            self.activate(mutate=lambda d:d.update(status='REVOKED'))
    def test_T136_runner_parent_tree_identity(self):
        from unittest.mock import patch
        from integration_catalog import run_fu_fixture
        with patch('integration_catalog.tree_identities',return_value={}):
            with self.assertRaisesRegex(CatalogError,'fu_execution_identity'):
                run_fu_fixture(Path('/tmp'),None,'C1',self.record,1)
    def test_T137_activation_config_required(self):
        import copy
        contract=copy.deepcopy(self.contract)
        del contract['fu_activation']
        with self.assertRaisesRegex(premerge.Refusal,'fu_activation_missing_for_registered_revisions'):
            premerge.trusted_fu_release(object(),contract,{'base_ref':'integration/step3-v4'},{'decision':'OD-TEST-ONLY'})
    def test_T138_contract_target_activation_required(self):
        import copy
        from integration_catalog import contract_target
        contract=copy.deepcopy(self.contract)
        del contract['fu_activation']
        with self.assertRaisesRegex(CatalogError,'fu_activation_missing'):
            contract_target(contract,list(self.identities))
    def test_T139_anchor_target(self):
        from integration_catalog import contract_target
        self.assertEqual(contract_target(self.contract,['docs/evidence/test.json']),'FU-RELEASE-ANCHOR')
    def test_T140_anchor_not_isolated(self):
        from integration_catalog import contract_target
        with self.assertRaisesRegex(CatalogError,'fu_anchor_not_isolated'):
            contract_target(self.contract,['docs/evidence/test.json','docs/evidence/other.json'])
    def test_T141_anchor_record_exact(self):
        from integration_catalog import validate_anchor_record
        raw=json.dumps(self.record_doc)
        anchor={'schema':1,'decision_id':'OD-HO-06-TEST','evidence_commit':'a'*40,'evidence_sha256':sha256_text(raw),'evidence_path':'M1/TEST/decision.json'}
        result=validate_anchor_record(self.contract,anchor,raw,initial_tree=self.initial_tree,reg_tree={},initial_commit=self.initial,now=self.now)
        self.assertEqual(result['decision_id'],'OD-HO-06-TEST')
    def test_T142_anchor_record_digest(self):
        from integration_catalog import validate_anchor_record
        raw=json.dumps(self.record_doc)
        anchor={'schema':1,'decision_id':'OD-HO-06-TEST','evidence_commit':'a'*40,'evidence_sha256':'0'*64,'evidence_path':'M1/TEST/decision.json'}
        with self.assertRaisesRegex(CatalogError,'fu_release_digest'):
            validate_anchor_record(self.contract,anchor,raw,initial_tree=self.initial_tree,reg_tree={},initial_commit=self.initial,now=self.now)

def fixture_jobs(report, mapping):
    import impact
    import integration_catalog as cat
    plan = impact.pack_plan(report, impact.receipt(report, mapping, "plan"))
    needs = {"plan": {"result": "success", "outputs": plan}}
    for name in cat.PHYSICAL:
        if name not in report["selected_shards"]:
            needs[name] = {"result": "skipped", "outputs": {}}
            continue
        lane = "7" * 64 if name == "shard_terraform" and report["mode"] == "FULL" else None
        record = impact.receipt(report, mapping, name, lane)
        needs[name] = {"result": "success", "outputs": {"receipt": impact.compact(record)}}
    return needs


class ParallelPolicyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import impact
        import terraform_lane_runner as runner
        import integration_catalog as cat
        from integration_full_route import SUCCESSORS
        cls.successors = SUCCESSORS
        cls.head, cls.base, cls.tree = "a"*40, "b"*40, "c"*40
        cls.i, cls.r, cls.cat = impact, runner, cat
        tree = impact.Tree()
        cls.mapping = impact.load_map(tree)
        cls.blocks = impact.Steps(tree, cls.mapping).by_id
        cls.workflow = impact.yaml.safe_load((impact.REPO/impact.GEN_FILES[0]).read_text())["jobs"]

    def setUp(self):
        self.root = patch.object(self.r,"root_report",return_value=dict(status="passed",aws_api_calls=0,native_tests=1))
        self.root.start()
        self.addCleanup(self.root.stop)

    def fixture(self, full=True, selected=()):
        report = self.i.sharded_report(self.mapping, {
            "base":"a"*40, "head":"b"*40, "tested_tree":"c"*40, "full_ci_required":full,
            "changed":[{"status":"M","path":"README.md","steps":list(selected),"reasons":["fixture"],"high_risk":[]}],
            "changed_step_definitions":[], "notes":[], "artifacts":{p:"e"*64 for p in self.i.GEN_FILES},
            "high_risk":{}, "owner_dispatch_required":False, "full_ci_automatic":full,
            "expected_counts":{"changed_suites":[], "approved_reductions":[]},
            "identity":{"event_head":"f"*40, "pr":3, "GITHUB_RUN_ATTEMPT":"1",
                        "GITHUB_REPOSITORY":"fixture/portfolio","GITHUB_RUN_ID":"21"},
            "selected":list(selected), "always":self.mapping["steps"]["always"]})
        report["plan_sha256"] = self.i.plan_hash(report, self.mapping)
        self.i.bound_report(report)
        return report, fixture_jobs(report, self.mapping)

    def trace(self, reverse=False):
        rows = []
        values = dict(zip(self.r.A + self.r.B, [1,31,24,39,None,None,57,189,37,100,None,20,23,21,15,40,55,36,84,48,20]))
        def add(phase, task, lane, start, end):
            rows.append(dict(phase=phase, id=task, lane=lane, slot=self.r.slot(phase,task),
                             rc=0, signal=None, cleanup_ok=True, start_ns=start, end_ns=end,
                             output_count=values[task] if phase=="run" else None,
                             finished=task in ("reference", "lambda_workload")))
        for pos,(phase,name) in enumerate(self.r.schedule()):
            add(phase, name, "prep", pos*2+1, pos*2+2)
        for i,name in enumerate(self.r.A):
            start = 50 + i*3 if i < 7 else 90 + (i-7)*10
            add("run", name, "A", start, start+8 if i >= 7 else start+2)
        for i,name in enumerate(self.r.B):
            start = 51+i*3 if i<2 else 95+(i-2)*(2 if reverse else 6)
            add("run",name,"B",start,start+1)
        return rows

    def test_T146_full_inventory(self):
        r,n = self.fixture()
        expected = {
            "plan":"format hygiene",
            "shard_registry":"integration_contracts",
            "shard_runtime":"kubernetes_runtime kubernetes_runtime_plan",
            "shard_runtime_apply":"kubernetes_runtime_apply kubernetes_certificates image_mirror",
            "shard_contracts":"ci_policy emulator_contracts_unit emulator_contracts_rehearsal emulator_contracts_ledger_tests emulator_contracts_ledger_check",
            "shard_terraform":("provider_cache disk_cleanup storage_after_cleanup terraform storage_final "
                 "dev storage_after_first_init cognito committed_values toolkit storage_after_modules "
                 "root_integration secrets account_policies iam reference self_tests lambda_workload artifact_bucket "
                 "http_api r1_r2_guards network platform eks_platform private_ingress vpc api rest_core tfstate registry "
                 "developer_access cloudwatch_logs")}
        for job, identifiers in expected.items():
            actual = strict_json(n[job]["outputs"]["receipt"])
            self.assertEqual(actual["logical_ids"],sorted(identifiers.split()))
        self.assertEqual((len(r["selected"]), len(r["selected_shards"])), (36,5))
        self.assertEqual(self.i.verify_job_results(r,n,self.mapping)["logical_count"],45)
        self.assertEqual([len(self.i.inventory(r,self.mapping,j)[2]) for j in
                          ("plan","shard_contracts","shard_registry","shard_runtime","shard_runtime_apply",
                           "shard_terraform")], [2,5,1,2,3,32])

    def test_T147_valid_partial(self):
        r,n = self.fixture(False)
        self.assertEqual(self.i.verify_job_results(r,n,self.mapping)["logical_count"],8)
        self.assertEqual(sum(v["result"]=="skipped" for v in n.values()),3)
        n["shard_registry"]["outputs"]={"receipt":""}
        self.assertEqual(self.i.verify_job_results(r,n,self.mapping)["logical_count"],8)
        import test_ci
        docs = test_ci.analysis().select([("M","README.md")])
        self.assertEqual(self.i.sharded_report(self.mapping,docs)["selected"],[])

    def test_T148_impact_in_place(self):
        import test_ci
        analysis = test_ci.analysis()
        real = analysis.select([("M","infra/modules/vpc/"+"main.tf")])
        self.assertTrue({"dev","storage_after_first_init","vpc","network"} <= set(real["selected"]))
        self.assertEqual(self.i.sharded_report(self.mapping,real)["mode"],"FULL")
        items=(("infra/modules/vpc/"+"outputs.tf", {"dev","storage_after_first_init","vpc","network"}),
               ("scripts/local-workflow/"+"k8s_runtime_apply.py",
                {"kubernetes_runtime","kubernetes_runtime_plan","kubernetes_runtime_apply"}))
        for path,expected in items:
            with self.subTest(path=path):
                report=analysis.select([("M",path)])
                partial=self.i.sharded_report(self.mapping,report)
                self.assertEqual(partial["mode"],"IMPACT")
                if path.endswith("k8s_runtime_apply.py"):
                    self.assertEqual(report["selected"], ["kubernetes_runtime", "kubernetes_runtime_plan",
                                                          "kubernetes_runtime_apply",
                                                          "emulator_contracts_ledger_tests"])
                    self.assertEqual(partial["selected"], report["selected"])
                jobs=[self.i.inventory(partial,self.mapping,job) for job in partial["selected_shards"]]
                live=set().union(*(row[1] for row in jobs))
                self.assertTrue(expected <= live and expected <= {step for row in jobs for step in row[2]})
                self.assertNotIn("lane_batch",live)
        for key,job in (("network","shard_terraform"),("secrets","shard_terraform"),
                        ("integration_contracts","shard_registry"),("kubernetes_runtime","shard_runtime")):
            with self.subTest(key=key):
                selected = analysis.expand(["dev",key,"emulator_contracts_unit"])
                self.assertEqual(set(selected),{"dev","storage_after_first_init",key,"emulator_contracts_unit"})
                r,n = self.fixture(False,selected)
                self.assertEqual(r["selected_shards"], sorted({"shard_contracts","shard_terraform",job}))
                _,live,owned = self.i.inventory(r,self.mapping,job)
                self.assertIn(key,live)
                self.assertIn(key,owned)
                self.assertNotIn("lane_batch",live)
                self.assertEqual(self.i.verify_job_results(r,n,self.mapping)["logical_count"],12)

    def test_T149_reconstruction(self):
        self.assertEqual(len(self.r.schedule()),19)
        tasks=self.r.TASKS.read_bytes().decode("utf-8")
        self.assertTrue(tasks.startswith(self.r.HEADER+"\n") and tasks.endswith(self.r.TRAILER))
        cases=tasks[len(self.r.HEADER)+1:-len(self.r.TRAILER)].split("\n;;\n")
        self.assertEqual(cases.pop(),"")
        stored={}
        for case in cases:
            key,sep,fragment=case.partition(")\n")
            self.assertTrue(sep)
            self.assertNotIn(key,stored)
            stored[key]=fragment+"\n"
        expected={phase+"/"+name for phase,name in self.r.schedule()}|{"run/"+name for name in self.r.A+self.r.B}
        self.assertEqual(len(stored),40)
        self.assertEqual(set(stored),expected)
        for name in self.r.A+self.r.B:
            block = self.blocks[name]
            prep=[stored[phase+"/"+name] for phase,item in self.r.schedule() if item==name]
            body=stored["run/"+name]
            self.assertEqual((prep,body),self.r.split_step(block))
            original=block["run"]
            self.assertEqual(self.r.reconstruct(name,prep,body),original)
            self.assertEqual(block["wd"] or ".", self.r.WD[name])
            self.assertEqual(body.count(self.r.NOTICE),int(name=="lambda_workload"))
            if name=="lambda_workload":
                self.assertIn(self.r.init_line(name)+self.r.NOTICE+"\n",body)
            if name in self.r.DOUBLE:
                self.assertEqual(prep[1],prep[0].split('cp "$root/')[0]+'cd "$root"\n'+self.r.init_line(name))
            if not prep:
                self.assertEqual(body.replace(self.r.NOTICE+"\n",""), original)
            else:
                lines = original.splitlines(keepends=True)
                cuts = [i for i,l in enumerate(lines) if l.startswith("terraform init ")]
                self.assertEqual(len(prep), len(cuts))
                self.assertEqual(prep[0], "".join(lines[:cuts[0]+1]))
                for i in reversed(cuts):
                    lines.pop(i)
                    if lines[i-1].startswith('cp "'):
                        lines.pop(i-1)
                self.assertEqual(body,"".join(lines))
                self.assertEqual(block["wd"] or ".", self.r.WD[name])

    def drive(self, reverse=False, fault=None):
        """Mock OS process boundaries only. Use real start, tick, slots, claims, log and shutdown."""
        from contextlib import ExitStack, redirect_stdout
        from types import SimpleNamespace
        r = self.r
        self.events, self.killed, self.reaped, self.started = [], [], [], []
        self.console = io.StringIO()
        fixed = dict(cpus=4, available=12*1024**3, free=10*1024**3, peak=None, oom=0)
        with ExitStack() as stack:
            root = Path(stack.enter_context(tempfile.TemporaryDirectory())).resolve()
            work, temp = root/"repo", root/"temp"
            temp.mkdir()
            home = temp/"batch"
            home.mkdir()
            (temp/"terraform-plugin-cache").mkdir(mode=0o700)
            stack.enter_context(patch.object(r, "ROOT", work))
            stack.enter_context(patch.object(r, "resources", return_value=fixed))
            stack.enter_context(patch.object(r.time, "sleep"))
            stack.enter_context(redirect_stdout(self.console))
            env = {k:"fixture" for k in (*r.evidence.IDENTITY, "CI", "GITHUB_ACTIONS", "PATH")}
            env.update(RUNNER_TEMP=str(temp), TF_PLUGIN_CACHE_DIR=str(temp/"terraform-plugin-cache"),
                       GITHUB_WORKSPACE=str(work), GITHUB_RUN_ID="123", GITHUB_RUN_ATTEMPT="1",
                       GITHUB_ENV="blocked", GITHUB_PATH="blocked", GITHUB_STATE="blocked",
                       GITHUB_STEP_SUMMARY="blocked", PYTHONPATH="blocked", GITHUB_TOKEN="blocked")
            stack.enter_context(patch.dict(os.environ, env, clear=True))
            for config in {p for n in r.A+r.B for p in r.configs(n)} | {"infra/modules/cognito_auth"}:
                path = work / config
                path.mkdir(parents=True, exist_ok=True, mode=0o700)
                if config.startswith(r.REGION):
                    (path/r.LOCK).touch(mode=0o600)
            (work/r.WD["root_integration"]/".terraform").mkdir(mode=0o700)
            providers = set()

            def identity(path):
                providers.add(path)
                return 2 if fault == "provider" and path.name == "cognito_auth" else 1

            stack.enter_context(patch.object(r, "provider_identity", side_effect=identity))
            supervisor = r.Supervisor(home)
            if fault=="occupied":
                (temp/"network-tests.jsonl").touch(mode=0o600)
            if fault=="collision":
                supervisor.owner.reserved["fixture"]=({work/r.WD["network"]},{work/r.WD["network"]})
            values = {row["id"]: row["output_count"] for row in self.trace() if row["phase"] == "run"}
            by_pid = {}

            def spawn(cmd, **options):
                phase, name = cmd[-2:]
                pid = 200 + len(self.started)
                self.started.append((phase,name))
                self.events.append(("start",phase,name))
                by_pid[pid] = (phase,name)
                e = options["env"]
                self.assertFalse({"GITHUB_ENV","GITHUB_PATH","GITHUB_STATE","GITHUB_STEP_SUMMARY",
                                  "GITHUB_TOKEN","PYTHONPATH"} & e.keys())
                self.assertTrue(options["close_fds"] and options["start_new_session"])
                self.assertEqual(Path(e["HOME"]).parent, Path(e["TMPDIR"]).parent)
                self.assertEqual(Path(e["GITHUB_OUTPUT"]).parent, Path(e["TMPDIR"]).parent)
                if phase != "run" or name == "lambda_workload":
                    config = work / r.configs(name)[int(phase=="init1")]
                    (config/".terraform").mkdir(mode=0o700)
                    if config.is_relative_to(work/"infra/modules"):
                        (config/r.LOCK).touch(mode=0o600)
                if name == "lambda_workload" and fault != "notice":
                    self.assertIn(("end","run","reference"), self.events)
                    self.assertIn(("end","run","platform"), self.events)
                    Path(e["LANE_READY"]).touch(mode=0o600)
                    Path(e["LANE_READY"]).write_bytes(b"initialized\n")
                    self.events.append(("notice",phase,name))
                if name == "eks_platform" and phase == "run":
                    self.assertIn(("notice","run","lambda_workload"), self.events)
                    if fault == "replace":
                        replacement = temp/"replacement"
                        replacement.touch(mode=0o600)
                        replacement.write_bytes(b"initialized\n")
                        replacement.replace(supervisor.marker)
                if phase == "run":
                    for leaf in r.WRITES[name].split():
                        dest = Path(e["RUNNER_TEMP"])/leaf
                        if dest.parent != temp/r.REFDIR:
                            dest.touch(mode=0o600)
                    if values[name] is not None:
                        Path(e["GITHUB_OUTPUT"]).write_text("passed=%d\n" % values[name])
                    if name in r.evidence.CONSUMERS:
                        for service in r.evidence.SOURCES[name]:
                            r.evidence.target(temp,service).write_bytes(b"fixture")
                            r.evidence.capture(temp,name,service,e)
                            r.evidence.receipt_path(temp,service).chmod(0o600)
                        refs = r.evidence.verify(temp,name,e)
                        if fault=="tamper" and name=="reference":
                            r.evidence.target(temp,"ec2").write_bytes(b"other")
                        obj = dict(schema=1, identity=r.evidence.identity(e), references=refs, consumer_step=name,
                                   step_exit_code=0, outcome="success", error=None)
                        options["stdout"].write((r.MARKER+json.dumps(obj)+"\n").encode())
                    if name == "lambda_workload" and fault == "lambda_cancel":
                        supervisor.request_stop(15,None)
                    if name == "root_integration":
                        if fault == "cancel":
                            supervisor.request_stop(15,None)
                            supervisor.request_stop(2,None)
                        elif fault == "deadline":
                            supervisor.deadline = 0
                return SimpleNamespace(pid=pid,returncode=None)

            def exited(pid):
                phase,name = by_pid[pid]
                if phase == "run" and name == "lambda_workload" and fault=="peer":
                    return False
                if phase == "run" and name == ("network" if reverse else "root_integration"):
                    other = "self_tests" if reverse else "platform"
                    return ("end","run",other) in self.events
                return True

            def kill(pid):
                self.assertNotIn(pid,self.reaped)
                self.killed.append(pid)
                supervisor.request_stop(15,None)

            def reap(pid, end):
                phase,name = by_pid[pid]
                self.assertNotIn(pid,self.reaped)
                self.reaped.append(pid)
                self.events.append(("end",phase,name))
                if phase=="run" and name=="eks_platform" and fault=="peer":
                    return pid,set(),2 << 8
                if phase=="run" and name=="network":
                    if fault=="reap_timeout":
                        self.reaped.pop()
                        raise r.lifecycle.RunnerError("child_reap_timeout")
                    if fault=="residual":
                        return pid,{999},0
                    if fault in ("exit","signal"):
                        return pid,set(),(2 << 8) if fault=="exit" else 9
                return pid,set(),9 if pid in self.killed else 0

            def children():
                if ("end","run","network") in self.events and not supervisor.stopping:
                    if fault=="permission":
                        raise r.lifecycle.RunnerError("child_inventory_unobservable")
                    if fault=="orphan":
                        return {999}
                return set()

            stack.enter_context(patch.object(r.subprocess,"Popen",side_effect=spawn))
            for attr, fn in (("exited",exited),("reap",reap),("direct_children",children),("kill_owned",kill)):
                stack.enter_context(patch.object(r.lifecycle,attr,side_effect=fn))
            reclaim = stack.enter_context(patch.object(r.lifecycle,"reclaim_adopted",return_value=fault=="orphan"))
            try:
                supervisor.execute()
            finally:
                self.assertEqual(reclaim.call_count,1)
                self.assertEqual(len(self.killed),len(set(self.killed)))
                if fault != "reap_timeout":
                    self.assertEqual(len(self.reaped),len(self.started))
            self.assertEqual(len(providers),22)
            self.assertEqual(len(supervisor.rows),40)
            self.assertEqual(len(supervisor.drained),40)
            observations = [line for line in self.console.getvalue().splitlines()
                            if line.startswith("CI_LANE_READY_NS=")]
            self.assertEqual(observations, ["CI_LANE_READY_NS=" + str(supervisor.ready)])
            self.assertFalse(supervisor.owned or supervisor.active or self.killed)

    def test_T150_completion_order(self):
        for reverse in (False,True):
            self.drive(reverse)
            self.assertEqual(self.started[:19],self.r.schedule())
            self.assertEqual(sorted(self.started[19:]),sorted(("run",n) for n in self.r.A+self.r.B))
            a = self.events.index(("end","run","self_tests"))
            b = self.events.index(("end","run","platform"))
            self.assertEqual(a < b,reverse)
            self.assertLess(max(a,b),self.events.index(("start","run","lambda_workload")))
        import safety_checks
        steps = self.workflow["shard_terraform"]["steps"]
        self.assertIsNone(safety_checks.local_order("shard_terraform",steps))
        self.assertEqual([s["id"] for s in steps if s["id"] in {
            "lane_batch","committed_values","storage_after_modules","toolkit","storage_final"}],
            ["lane_batch","committed_values","storage_after_modules","toolkit","storage_final"])

    def test_T151_full_receipts(self):
        import draft_ci_route
        def case(api,pr,name,path):
            names = ["PR Safety CI", *premerge.SAFETY_SHARDS]
            return dict(run=10 if name in names else 20,attempt=1,app=15368,head="a"*40,tree="b"*40,
                        current_base="c"*40,pr=7,merge="f"*40,suite=30 if name in names else 31,workflow=path,job_names=names,
                        job=1+(names+["static-contracts"]).index(name))
        with patch.object(draft_ci_route,"latest_ci_run",side_effect=case):
            value = draft_ci_route.full_and_offline(None,{})
        self.assertEqual(len(value["full_shards"]),6)
        self.assertEqual(value["offline_contracts"]["run"],20)
        api=CIFixAPI()
        pr,_=premerge.bind_pull(api,api.event,api.base)
        for name,(path,_) in premerge.CHECKS.items():
            self.assertEqual(api.runs[name]["pull_requests"],[])
            self.assertEqual(premerge.latest_ci_run(api,pr,name,path)["pr"],7)

    def test_T152_bad_partitions(self):
        for selected, reason in ((["dev"],"companions"),(["reference"],"prerequisites")):
            report,_=self.fixture(False,("dev","storage_after_first_init"))
            report["selected"]=selected
            report["skipped"]=[s for s in self.mapping["steps"]["selectable"] if s not in selected]
            report["plan_sha256"]=self.i.plan_hash(report,self.mapping)
            with patch.object(self.i,"selection_closed"):
                coherent=fixture_jobs(report,self.mapping)
            with self.assertRaisesRegex(self.i.ImpactError,"incomplete_"+reason):
                self.i.verify_job_results(report,coherent,self.mapping)
            with self.assertRaisesRegex(self.i.ImpactError,"incomplete_"+reason):
                self.i.sharded_report(self.mapping,report)
        for bad in ("missing","duplicate","unknown","cycle","cross"):
            m = copy.deepcopy(self.mapping)
            group = m["shard_partition"]["shard_terraform"]
            if bad=="missing":
                group.pop()
            elif bad=="duplicate":
                group.append("dev")
            elif bad=="unknown":
                group.append("foreign")
            elif bad=="cycle":
                m["prerequisites"]["dev"]=["root_integration"]
            else:
                m["prerequisites"]["dev"]=["kubernetes_runtime"]
            with self.subTest(bad=bad), self.assertRaises(CatalogError):
                self.cat.require_layout(m)

    def test_T153_wrong_skip(self):
        import safety_checks
        text=(self.i.REPO/self.i.GEN_FILES[0]).read_text()
        change=text.replace("steps.impact.outputs.full_ci_required == 'true'", "steps.impact.outputs.full_ci_required == 'false'",1)
        self.assertIn("pr-safety-ci.yml:generated-policy-drift",safety_checks.check_workflow("pr-safety-ci.yml",change,self.mapping))
        r,n=self.fixture(False)
        n["shard_registry"]["outputs"]={"receipt":"unexpected"}
        with self.assertRaisesRegex(self.i.ImpactError,"unexpected_skipped_outputs"):
            self.i.verify_job_results(r,n,self.mapping)
        for full,name,outcome in ((False,"shard_registry","success"),(True,"shard_runtime","skipped")):
            r,n = self.fixture(full)
            n[name]["result"]=outcome
            with self.assertRaisesRegex(CatalogError,"wrong_shard_outcome"):
                self.i.verify_job_results(r,n,self.mapping)

    def test_T154_foreign_identity(self):
        for key in ("base","head","tested_tree","event_head","pr","GITHUB_RUN_ATTEMPT"):
            r,n=self.fixture()
            (r if key in r else r["identity"])[key]="9"*40
            with self.assertRaisesRegex(self.i.ImpactError,"local_plan_changed"):
                self.i.verify_job_results(r,n,self.mapping)

    def test_T155_tampered_plan(self):
        for key in ("changed","artifacts","selected"):
            r,n=self.fixture()
            if key=="changed":
                r[key][0]["path"]="elsewhere"
            elif key=="artifacts":
                r[key][self.i.GEN_FILES[0]]="9"*64
            else:
                r[key].reverse()
            with self.assertRaisesRegex(self.i.ImpactError,"local_plan_changed"):
                self.i.verify_job_results(r,n,self.mapping)

    def test_T156_bad_receipt(self):
        with tempfile.TemporaryDirectory() as folder:
            p=Path(folder)/"report"
            p.write_text('{"mode":"IMPACT","mode":"FULL"}')
            with self.assertRaisesRegex(CatalogError,"duplicate_json_key"):
                self.i.read_report(p)
            p.write_text('{"extra":true}')
            with self.assertRaisesRegex(self.i.ImpactError,"report_fields"):
                self.i.read_report(p)
        r,n=self.fixture()
        for field,invalid in (("integration_mode",False),("integration_mode","ANY"),
                              ("expected_counts",{"changed_suites":[],"approved_reductions":False}),
                              ("notes",[1]),("selected",False)):
            with self.assertRaisesRegex(self.i.ImpactError,"report_types"):
                self.i.bound_report({**r,field:invalid})
        n["shard_contracts"]["extra"]=True
        with self.assertRaisesRegex(self.i.ImpactError,"needs_record_fields"):
            self.i.verify_job_results(r,n,self.mapping)
        for value in ({},{"receipt":""},{"receipt":"{}","x":1},{"receipt":"0"*4097},
                      {"receipt":False},{"receipt":'{"schema":1,"schema":1}'}):
            r,n=self.fixture()
            n["shard_runtime"]["outputs"]=value
            with self.assertRaises((CatalogError,self.i.ImpactError)):
                self.i.verify_job_results(r,n,self.mapping)

    def test_T157_logical_mismatch(self):
        for extra in ([],["dev"],["image_mirror"]*4):
            r,n=self.fixture()
            o=n["shard_runtime"]["outputs"]
            o["receipt"]=self.i.compact({**json.loads(o["receipt"]), "logical_ids":extra})
            with self.assertRaisesRegex(self.i.ImpactError,"shard_receipt_mismatch"):
                self.i.verify_job_results(r,n,self.mapping)

    def test_T158_dual_or_missing_execution(self):
        report,_=self.fixture()
        ids,live,_=self.i.inventory(report,self.mapping,"shard_terraform")
        step = self.workflow["shard_terraform"]["steps"][-1]
        self.assertEqual(step["id"], "certify")
        self.assertEqual(step["run"].splitlines()[-1], "python3 scripts/ci/terraform_lane_runner.py --certify")
        with patch.dict(os.environ, GITHUB_JOB="shard_terraform", RUNNER_TEMP="/tmp/fixture"):
            with patch.object(self.i, "main", return_value=0) as verify_job:
                self.assertEqual(self.r.certify_job(), 0)
                verify_job.assert_called_once_with(
                    ["verify", "--report", "/tmp/fixture/pr-safety-impact.json", "--job", "shard_terraform"],
                    lane_reader=self.r.readback)
            with self.assertRaisesRegex(self.i.ImpactError, "lane_reader_missing"):
                self.i.certify(report,self.mapping,"shard_terraform",{})
            wrong = {"lane_batch": {"outputs": {"lane_sha256": "1" * 64}}}
            with self.assertRaisesRegex(self.i.ImpactError, "lane_receipt_mismatch"):
                self.i.certify(report,self.mapping,"shard_terraform",wrong,lane_reader=lambda _: "2" * 64)
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder,"report.json")
            path.write_text(json.dumps(report))
            for key,outcome in (("network","success"),("lane_batch","skipped"),("format","success")):
                results={k:dict.fromkeys(("outcome","conclusion"),"success" if k in live else "skipped") for k in ids}
                results[key]=dict.fromkeys(("outcome","conclusion"),outcome)
                with self.assertRaisesRegex(self.i.ImpactError,key):
                    self.i.verify(path,self.i.REPO/self.i.GEN_FILES[0],results,"shard_terraform")

            partial,_=self.fixture(False)
            ids,live,_=self.i.inventory(partial,self.mapping,"shard_terraform")
            path.write_text(json.dumps(partial))
            results={k:dict.fromkeys(("outcome","conclusion"),"success" if k in live else "skipped") for k in ids}
            results["lane_batch"]["outputs"]={"lane_sha256":"a"*64}
            with self.assertRaisesRegex(self.i.ImpactError,"unexpected_skipped_step_outputs:lane_batch"):
                self.i.verify(path,self.i.REPO/self.i.GEN_FILES[0],results,"shard_terraform")

    def test_T159_unreviewed_extraction(self):
        for name in self.r.DOUBLE:
            parts,body=self.r.split_step(self.blocks[name])
            for first,second in ((parts[0].replace("cp ","mv "),parts[1]),
                                 (parts[0].replace("$root/","$other/"),parts[1]),
                                 (parts[0],parts[1].replace('$root','$other'))):
                with self.assertRaises(self.r.LaneError):
                    self.r.reconstruct(name,[first,second],body)
        parts,body=self.r.split_step(self.blocks["lambda_workload"])
        tag=self.r.NOTICE+"\n"
        for altered in (body.replace(tag,""),tag+body.replace(tag,""),body+tag):
            with self.assertRaises(self.r.LaneError):
                self.r.reconstruct("lambda_workload",parts,altered)
        block=self.blocks["network"]
        with self.assertRaisesRegex(self.r.LaneError,"setup_boundary"):
            self.r.split_step({**block,"run":block["run"].replace("terraform init ",'cd "$root"\nterraform init ')})
        for update in ({"run":block["run"]+"terraform init -input=false\n"},
                       {"raw":block["raw"].replace("run: |","run: >")},{"wd":"infra/other"},
                       {"run":block["run"].replace("-backend=false","-backend=true")}):
            with self.assertRaises(self.r.LaneError):
                self.r.split_step({**block,**update})
        with self.assertRaises(CatalogError):
            check_generated(self.r.TASKS.read_text(),self.r.TASKS.read_text()+"# drift\n")

    def test_T160_bad_preparation(self):
        with self.assertRaisesRegex(self.r.LaneError,"provider_inventory"):
            self.drive(fault="provider")
        self.assertNotIn("CI_LANE_READY_NS=", self.console.getvalue())
        rows=self.trace()
        rows[0]=rows[1].copy()
        with self.assertRaisesRegex(self.r.LaneError,"lane_inventory"):
            self.r.assert_log(rows,94)
        import safety_checks
        steps=copy.deepcopy(self.workflow["shard_terraform"]["steps"])
        a,b=[next(i for i,s in enumerate(steps) if s["id"]==name) for name in ("lane_batch","committed_values")]
        steps[a],steps[b]=steps[b],steps[a]
        self.assertEqual(safety_checks.local_order("shard_terraform",steps),"lane-order")
        holder=self.r.Supervisor.__new__(self.r.Supervisor)
        holder.active,holder.cancel,holder.stopping,holder.deadline={},None,False,float("inf")
        holder.rows,holder.ready=[],None
        with self.assertRaisesRegex(self.r.LaneError,"incomplete_setup"):
            holder.start("A","root_integration")
        holder.rows=[dict(id="network",phase="init0")]
        with self.assertRaisesRegex(self.r.LaneError,"setup_order"):
            holder.start("prep","network","init0")
        holder.active={"prep":object()}
        with self.assertRaisesRegex(self.r.LaneError,"unauthorized_task"):
            holder.start("prep","platform","init0")
        with self.assertRaisesRegex(self.r.LaneError,"missing_barrier"):
            self.r.check_barrier("run","eks_platform",None)
        with self.assertRaisesRegex(self.r.LaneError,"late_initialization"):
            self.r.check_barrier("init0","eks_platform",94)
        for index in (0,1,18):
            rows=self.trace()
            rows[index]["end_ns"]=51
            with self.assertRaisesRegex(self.r.LaneError,"lane_order"):
                self.r.assert_log(rows,94)
        for ready in (0,89,100):
            with self.assertRaises(self.r.LaneError):
                self.r.assert_log(self.trace(),ready)

    def test_T161_unsafe_paths(self):
        for key in ("TF_DATA_DIR","TF_CLI_ARGS_test","TF_VAR_override","PYTHONOPTIMIZE","AWS_PROFILE"):
            with self.assertRaisesRegex(self.r.LaneError,"unexpected_environment"):
                self.r.environment({key:"1"},Path("/tmp"),Path("/tmp/out"))
        with self.assertRaisesRegex(self.r.LaneError,"unauthorized_task"):
            holder=self.r.Supervisor.__new__(self.r.Supervisor)
            holder.active,holder.cancel,holder.stopping,holder.deadline={},None,False,float("inf")
            holder.start("A","foreign")
        with self.assertRaisesRegex(self.r.LaneError,"working_directory_collision"):
            self.drive(fault="collision")
        with self.assertRaisesRegex(self.r.LaneError,"unsafe_local_path"):
            self.drive(fault="occupied")
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            p=root/"marker"
            p.touch(mode=0o600)
            os.link(p,root/"alias")
            with self.assertRaisesRegex(self.r.LaneError,"unsafe_owner_or_type"):
                self.r.stamp(p)
            (root/"alias").unlink()
            p.chmod(0o666)
            with self.assertRaisesRegex(self.r.LaneError,"unsafe_owner_or_type"):
                self.r.stamp(p)
            with self.assertRaises(self.r.LaneError):
                self.r.safe(p,root,new=True)
            p.unlink()
            p.symlink_to(root/"unknown")
            with self.assertRaises(self.r.LaneError):
                self.r.safe(p,root)
            with self.assertRaises(self.r.LaneError):
                self.r.safe(root.parent,root)

    def test_T162_abnormal_exit(self):
        for fault,reason in (("exit","child_failed"),("signal","child_failed"),("deadline","lane_deadline"),
                             ("cancel","cancelled")):
            with self.assertRaisesRegex(self.r.LaneError,reason):
                self.drive(fault=fault)
            self.assertEqual([name for phase,name in self.started if phase=="run"],
                             ["root_integration"] if fault in ("deadline","cancel") else ["root_integration","network"])
            self.assertEqual(self.killed,[219])
        for key,val in (("rc",1),("rc",False),("rc",0.0),("signal",9),("end_ns",0),("start_ns",True),
                        ("end_ns",999.0),("slot","foreign")):
            rows=self.trace()
            rows[-1][key]=val
            with self.assertRaisesRegex(self.r.LaneError,"lane_outcome"):
                self.r.assert_log(rows,94)
        s=self.r.Supervisor.__new__(self.r.Supervisor)
        s.deadline=0
        with self.assertRaisesRegex(self.r.LaneError,"lane_deadline"):
            s.tick()

    def test_T163_cleanup_missing_or_partial(self):
        for fault,reason in (("orphan","orphan_child"),("permission","child_inventory_unobservable"),
                             ("residual","descendant_survived"),("reap_timeout","child_reap_timeout")):
            with self.assertRaisesRegex((self.r.LaneError,self.r.lifecycle.RunnerError),reason):
                self.drive(fault=fault)
            self.assertEqual(len(self.started),21)
            self.assertEqual(self.killed,[219,220] if fault=="reap_timeout" else [219])
            if fault in ("orphan","reap_timeout"):
                self.assertIn("CI_LANE_CLEANUP_FAILED",self.console.getvalue())
        rows=self.trace()
        rows[0]["cleanup_ok"]=False
        with self.assertRaisesRegex(self.r.LaneError,"lane_outcome"):
            self.r.assert_log(rows,94)
        with self.assertRaisesRegex(self.r.LaneError,"lane_count"):
            self.r.assert_log(rows[:-1],94)
        with self.assertRaisesRegex(self.r.LaneError,"lane_inventory"):
            self.r.assert_log(rows[:-1]+[rows[1]],94)

    def test_T164_bad_child_output(self):
        with self.assertRaisesRegex(self.r.LaneError,"root_report_count"):
            self.r.parse_count("root_integration",b"passed=2\n")
        for data in (b"",b"passed=15\nbad=x\n",b"passed=15\npassed=15\n",b"passed=14\n"):
            with self.assertRaises(self.r.LaneError):
                self.r.parse_count("network",data)
        with self.assertRaises(self.r.LaneError):
            self.r.parse_count("self_tests",b"passed=15\n")

    def test_T165_lifecycle(self):
        from contextlib import redirect_stdout
        r=self.r
        for name in ("lambda_workload","reference"):
            payload = dict(schema=1,identity={"run":"test"},references=[],consumer_step=name,step_exit_code=0,
                           outcome="success",error=None)
            row=r.MARKER+json.dumps(payload)
            def unreadable():
                yield row
                raise OSError("private child detail")
            def record(**kw):
                return r.MARKER+json.dumps(dict(payload,**kw))
            cases = (([],1,"missing"),([row,row],0,"duplicate"),([record(step_exit_code=False)],0,"invalid"),
                     ([r.MARKER+json.dumps({k:v for k,v in payload.items() if k!="error"})],0,"invalid"),
                     ([record(identity={})],0,"unverified"),([record(references=[{}])],0,"unverified"),
                     ([record(step_exit_code=2,outcome="failure")],1,"failed"),
                     ([record(step_exit_code=2,outcome="failure")],2,"trap_mismatch"),
                     ([record(error="private child detail",outcome="failure")],1,"unverified"),
                     ([row],-15,"trap_mismatch"),([], -9,"missing"),(unreadable(),0,"read_error"))
            with patch.object(r.evidence,"identity",return_value=payload["identity"]), \
                 patch.object(r.evidence,"verify",return_value=[]),patch.dict(os.environ,{"RUNNER_TEMP":"/tmp"}):
                out=io.StringIO()
                with redirect_stdout(out):
                    self.assertTrue(r.consume(["Actual private child detail",row],name,0))
                self.assertNotIn("private child detail",out.getvalue())
                self.assertEqual(out.getvalue().count("CI_LANE_REFERENCE_CLOSE="),1)
                self.assertEqual(out.getvalue().count(r.MARKER),1)
                for output,status,state in cases:
                    out=io.StringIO()
                    with redirect_stdout(out), self.assertRaisesRegex(r.LaneError,"finish_record:"+state):
                        r.consume(output,name,status)
                    self.assertEqual(out.getvalue().count("CI_LANE_REFERENCE_CLOSE="),1)
                    self.assertNotIn("private child detail",out.getvalue())
                    self.assertNotIn(r.MARKER,out.getvalue())
                    diagnostic=strict_json(out.getvalue().split("=",1)[1])
                    self.assertEqual(diagnostic["state"],state)
                    if state=="failed":
                        self.assertEqual((diagnostic["original_rc"],diagnostic["rc"]),(2,1))
                    if status<0:
                        self.assertEqual(diagnostic["signal"],-status)
        with self.assertRaisesRegex(r.LaneError,"finish_record:unverified"):
            self.drive(fault="tamper")
        self.assertNotIn(("run","lambda_workload"),self.started)
        self.assertEqual(self.console.getvalue().count("CI_LANE_REFERENCE_CLOSE="),1)
        self.assertNotIn(r.MARKER,self.console.getvalue())
        for fault,reason in (("notice","missing_barrier"),("replace","barrier_changed"),
                             ("peer","child_failed"),("lambda_cancel","cancelled")):
            with self.assertRaisesRegex(r.LaneError,reason):
                self.drive(fault=fault)
            self.assertEqual(self.console.getvalue().count("CI_LANE_REFERENCE_CLOSE="),2)
            if fault in ("peer","lambda_cancel","notice"):
                self.assertIn("CI_LANE_FINALIZATION_INCOMPLETE",self.console.getvalue())
                self.assertNotIn(("run","artifact_bucket"),self.started)
        tasks=r.TASKS.read_text()
        self.assertEqual(tasks.count(r.NOTICE),1)
        self.assertLess(tasks.index("run/reference)"),tasks.index(r.NOTICE))

    def test_T166_local_installation(self):
        import safety_checks
        text=(self.i.REPO/self.i.GEN_FILES[0]).read_text()
        for name in ("plan","shard_terraform","shard_registry"):
            steps=copy.deepcopy(self.workflow[name]["steps"])
            install=next(s for s in steps if s["id"]=="terraform")
            install["run"]="terraform version\n"+install["run"]
            self.assertEqual(safety_checks.local_order(name,steps),"early-terraform")
            install["run"]=install["run"].replace("integration_provenance.py --install","other.py --install")
            self.assertEqual(safety_checks.local_order(name,steps),"local-signature")
            with tempfile.TemporaryDirectory() as t:
                local=Path(t).resolve()/name
                binary=local/"terraform-provenance.F1xT00/bin/terraform"
                binary.parent.mkdir(parents=True)
                binary.touch(mode=0o700)
                self.i.local_binary(str(binary),local,str(binary))
                for root,active in ((local.parent/"foreign",str(binary)),(local,"/other/terraform")):
                    with self.assertRaisesRegex(self.i.ImpactError,"terraform_binary_missing"):
                        self.i.local_binary(str(binary),root,active)
            base,tail=text.split("\n  "+name+":\n",1)
            edited=tail.replace("integration_provenance.py --install", "unverified.py --install",1)
            self.assertNotEqual(edited,tail)
            self.assertIn("pr-safety-ci.yml:generated-policy-drift",safety_checks.check_workflow(
                "pr-safety-ci.yml",base+"\n  "+name+":\n"+edited,self.mapping))

    def test_T167_missing_safety(self):
        import safety_checks
        text=(self.i.REPO/self.i.GEN_FILES[0]).read_text()
        for name,job in self.workflow.items():
            steps=copy.deepcopy(job["steps"])
            self.assertIsNone(safety_checks.local_order(name,steps))
            impact=next(s for s in steps if s["id"]=="impact")
            impact["run"]=impact["run"].replace("integration_evidence.py closure","omitted")
            self.assertEqual(safety_checks.local_order(name,steps),"local-closure")
        for source in ("id: changed_files","id: ci_policy","integration_evidence.py closure"):
            self.assertIn(source,text)
            self.assertIn("pr-safety-ci.yml:generated-policy-drift",safety_checks.check_workflow(
                "pr-safety-ci.yml",text.replace(source,"misplaced",1),self.mapping)
                if not source.startswith("id:") else safety_checks.check_workflow(
                    "pr-safety-ci.yml",text.replace(source,"id: missing",1),self.mapping))

    def test_T168_foreign_jobs(self):
        names=["PR Safety CI",*premerge.SAFETY_SHARDS]
        for bad in (names[:-1],names+["other"],names[:-1]+[names[1]]):
            self.assertFalse(premerge.exact_safety_jobs(bad))
        for state in ("cancelled","pending"):
            api=CIFixAPI()
            pr,_=premerge.bind_pull(api,api.event,api.base)
            api.jobs["PR Safety CI"][0]["conclusion"]=state
            with self.assertRaisesRegex(premerge.Refusal,"job_identity_or_outcome"):
                premerge.latest_ci_run(api,pr,"PR Safety CI",premerge.CHECKS["PR Safety CI"][0])
        for field in ("attempt","suite","run","app","tree","pr","merge"):
            receipts=FullRouteTests.safety_receipts(self)
            receipts["PR Safety Runtime"][field]=999
            with patch.object(premerge,"latest_ci_run",side_effect=lambda api,pr,name,path:receipts[name]):
                with self.assertRaisesRegex(premerge.Refusal,"full_pr_safety_shard_identity"):
                    premerge.required_route_runs(None,{"base_ref":next(iter(self.successors))},{"mode":"FULL"})

    def test_T169_false_full_and_offline(self):
        r,n=self.fixture()
        r["full_ci_required"]=False
        with self.assertRaisesRegex(self.i.ImpactError,"mode_mismatch"):
            self.i.verify_job_results(r,n,self.mapping)
        import draft_ci_route
        from draft_trusted_manifest import Rejected
        receipts=FullRouteTests.safety_receipts(self)
        for field,value in (("suite",300),("tree","f"*40),("pr",9),("head","f"*40),("current_base","e"*40),
                            ("app",1),("attempt",2),("merge","a"*40)):
            wrong=copy.deepcopy(receipts)
            wrong["static-contracts"][field]=value
            with patch.object(draft_ci_route,"latest_ci_run",side_effect=lambda api,pr,name,path:wrong[name]), \
                 self.assertRaisesRegex(Rejected,"offline-origin"):
                draft_ci_route.full_and_offline(None,{})
            with patch.object(premerge,"latest_ci_run",side_effect=lambda api,pr,name,path:wrong[name]), \
                 self.assertRaises(premerge.Refusal):
                premerge.required_route_runs(None,{"base_ref":next(iter(self.successors))},{"mode":"FULL"})
        for point in ("number","base","head","check","tree"):
            api=CIFixAPI()
            pr,_=premerge.bind_pull(api,api.event,api.base)
            name="static-contracts"
            link=copy.deepcopy(api.raw)
            reason="run_pr_"+point
            if point=="check":
                api.checks[name][0]["pull_requests"]=[]
                reason="run_pr_unverified"
            elif point=="tree":
                api.rows["/git/commits/"+api.merge]["tree"]["sha"]="f"*40
            else:
                if point=="number":
                    link["number"]=8
                else:
                    link[point]["sha"]="f"*40
                api.rows["/actions/runs/102"]["pull_requests"]=[link]
            with self.assertRaisesRegex(premerge.Refusal,reason):
                premerge.latest_ci_run(api,pr,name,premerge.CHECKS[name][0])
        downgraded,_=self.fixture(False)
        downgraded["changed"][0]["path"]="CLAUDE"+".md"
        with self.assertRaisesRegex(self.i.ImpactError,"full_downgrade"):
            self.i.sharded_report(self.mapping,downgraded)
        receipts["static-contracts"]["run"]=100
        with patch.object(draft_ci_route,"latest_ci_run",side_effect=lambda api,pr,name,path:receipts[name]):
            with self.assertRaisesRegex(Rejected,"offline-origin"):
                draft_ci_route.full_and_offline(None,{})


def historical_runner_fixture(case, impact, revision):
    """Project the admission and public Git preamble onto two pinned pre-gate fixtures."""
    pins = {
        REVIEWED_MAIN: "8c3831bfd84dc3c4be0f54058a3ee2c38c019c50173398c103430fe5c1697f1f",
        "947ef4090332deb6f05cfc8ba52d3aa222723e1b": "cba9ba2573f1a27aea1c188bc44aa0edac7e0e66a1aee0aff4890b194ddda059",
    }
    path = ".github/workflows/aws-emulator-contracts.yml"
    historical = impact.Tree(revision)
    original = historical.read(path)
    case.assertEqual(hashlib.sha256(original.encode()).hexdigest(), pins[revision])
    with case.assertRaisesRegex(impact.ImpactError, "^contracts_runner_gate$"):
        impact.Steps(historical, impact.load_map(historical))
    current = impact.Tree()
    _, steps = impact.workflow_steps(current, path, "static-contracts")
    case.assertEqual(steps[0]["id"], "runner_gate")
    gate = steps[0]["raw"]
    case.assertEqual(hashlib.sha256(gate.encode()).hexdigest(),
                     "c18b84afe49ea83e15f0cbf61c7e36523970e5e5ea9aa64a6fcdd3ed31835b05")
    marker = "    steps:\n"
    case.assertEqual(original.count(marker), 1)
    projected = original.replace(marker, marker + gate + "\n", 1)
    with case.assertRaisesRegex(impact.ImpactError, "^contracts_public_git$"):
        prior = historical.with_files({path: projected})
        impact.Steps(prior, impact.load_map(prior))
    _, legacy = impact.workflow_steps(historical, path, "static-contracts")
    case.assertEqual(len(legacy), 5)
    case.assertEqual(legacy[0]["uses"], "actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1")
    case.assertEqual(hashlib.sha256(steps[1]["raw"].encode()).hexdigest(),
                     "25155818b146f52bfd9e2e4c7f6d2a7cacc98655ccbe318d0a8fe0166c6084bb")
    case.assertEqual(projected.count(legacy[0]["raw"]), 1)
    projected = projected.replace(legacy[0]["raw"], steps[1]["raw"], 1)
    return historical.with_files({path: projected})


# Fixed, predeclared mutation-case identities from the approved manifest.
MUTATION_IDS = frozenset(("T02", "T03", "T04", "T05", "T07", "T09", "T11", "T12", "T15",
                          "T16", "T17", "T20", "T21", "T22", "T25", "T27", "T29", "T34", "T36", 'T38', 'T39', 'T40', 'T41', 'T42', 'T43', 'T44', 'T45', 'T46', 'T47', 'T48', 'T49', 'T50', 'T51', 'T52', 'T53', 'T54', 'T55', 'T56', 'T58', 'T59', 'T60', 'T61', 'T62', 'T63', 'T64', 'T66', 'T67', 'T68', 'T70', 'T72', 'T73', 'T75', 'T77', 'T79', 'T80', 'T83', 'T84', 'T85', 'T86', 'T87', 'T88', 'T89', 'T90', 'T95', 'T96', 'T97', 'T98', 'T99', 'T100', 'T103', 'T104', 'T106', 'T107', 'T109', 'T110', 'T111', 'T112', 'T113', 'T115', 'T116', 'T117', 'T118', 'T119', 'T120', 'T121', 'T123', 'T124', 'T125', 'T126', 'T127', 'T128', 'T129', 'T130', 'T131', 'T132', 'T135', 'T136', "T137", "T138", "T140", "T142", "T144", "T145",
                          "T152", "T153", "T154", "T155", "T156", "T157", "T158", "T159", "T160", "T161", "T162", "T163", "T164", "T165", "T166", "T167", "T168", "T169"))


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
    expected_ids = {"T%02d" % i for i in range(1, 170)}
    if (not result.wasSuccessful() or result.skipped or result.expectedFailures or result.unexpectedSuccesses
            or result.testsRun != expected["tests"] or result.passed_ids != expected_ids
            or len(result.passed_ids & MUTATION_IDS) != expected["mutations"]):
        raise SystemExit("CI-INT contract tests failed, skipped, duplicated or changed reviewed identities/counts.")
    print("CI-INT contract fixtures passed:", result.testsRun, "- fixed negative cases detected:",
          len(result.passed_ids & MUTATION_IDS))

    from test_w1_c3_legacy_successor import run_reviewed
    run_reviewed()
    run_w1b_reviewed()


def run_w1b_reviewed():
    from test_w1b_c3_formal_reader import FormalOffline
    from test_w1b_r8_projection import R8Projection
    from test_w1_c3_legacy_successor import ExactResult
    entries = (
        (FormalOffline, ('test_lifecycle_project_intent_and_retained_history', 'test_unread_generation_and_replay', 'test_revoke_and_uncertain_time_terminate_without_handoff', 'test_revoke_prior_to_consume_can_retire_but_not_consume', 'test_w1a_scope_not_a_registered_formal_scope', 'test_wrong_role_missing_approval_and_revoked_material', 'test_stale_grant_and_unrelated_receipt_do_not_consume_operation', 'test_fence_prevents_rollback_below_independent_floor', 'test_journal_restart_and_partial_publication', 'test_same_next_slot_cannot_be_written_twice', 'test_protected_listener_identity_and_local_peer')),
        (R8Projection, ('test_positive_all_edges_only_two_keys_independent_scope', 'test_every_enum_and_both_boolean_values', 'test_invalid_closed_types_dependency_or_context', 'test_missing_sibling_scope_receipt_expiration', 'test_legacy_preview_is_pure_and_preserves_crlf', 'test_commit_last_gate_keeps_preimage_when_expired', 'test_file_mode_and_pointer_rejection', 'test_14_file_protocol_preflight_late_change_and_partial_recovery_boundary')),
    )
    for case, roster in entries:
        actual = unittest.defaultTestLoader.getTestCaseNames(case)
        if len(actual) != len(roster) or set(actual) != set(roster):
            raise SystemExit("W1-B fixed identity mismatch: "+case.__name__)
        suite = unittest.TestSuite(case(name) for name in roster)
        ids = [test.id() for test in suite]
        res = unittest.TextTestRunner(verbosity=2,resultclass=ExactResult).run(suite)
        if (not res.wasSuccessful() or res.skipped or res.expectedFailures or res.unexpectedSuccesses
                or res.testsRun != len(roster) or res.passed != ids or len(set(ids)) != len(roster)):
            raise SystemExit("W1-B evidence incomplete: "+case.__name__)


if __name__ == "__main__":
    from expected_counts import load
    run_contract(load("ci_int_contract"))
