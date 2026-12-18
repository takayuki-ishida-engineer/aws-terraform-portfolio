"""Offline tests for promote.py (pre-implementation pass 7 and 8; Batch 12A SA06 section 6: written, not run).

Batch 12A (REL-07/11/12, split): the pure raw plans keep their 5 steps and the scoped plan
its 7 steps; the current gate (execute) denies before any runner call. The positive where
both sides reach SELECTION_BOUND_OFFLINE is not constructed: selection_contract compares
only DEV (inspect_operation returns the profile requirement for STG/PROD), so PR219-222
cannot be reached without a production change (SOURCE_GAP, held). The runner failure
branch (PR239-241) is reached only after an authorized comparison and is held.
Tests: NOT EXECUTED / Runtime: NOT VERIFIED / Activation: BLOCKED.
"""
import hashlib
import json
from datetime import datetime, timezone
import unittest
from pathlib import Path
import sys
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import promote  # noqa: E402
import selection_contract as sc  # noqa: E402

DIGEST = "sha256:" + "a" * 64
DEV = "000000000000.dkr.ecr.ca-central-1.amazonaws.com/demo-dev-ecr-synthetic-app@" + DIGEST
STG = "111111111111.dkr.ecr.ca-central-1.amazonaws.com/demo-stg-ecr-synthetic-app@" + DIGEST
IDENTITY = "https://github.com/owner/repo/.github/workflows/image-supply-chain.yml@refs/heads/main"
ISSUER = "https://token.actions.githubusercontent.com"


def verify_args(identity=IDENTITY):
    return ["--certificate-identity", identity, "--certificate-oidc-issuer", ISSUER]


class Promote(unittest.TestCase):
    def test_dev_to_stg_keeps_digest(self):
        result = promote.plan(DEV, "stg", "111111111111", "demo", IDENTITY)
        self.assertEqual(result["target"], STG)
        self.assertEqual(result["digest"], DIGEST)
        self.assertEqual([s[1] for s in result["steps"]],
                         ["verify", "verify-attestation", "copy", "verify", "verify-attestation"])
        v = verify_args()
        self.assertEqual(result, {
            "source": DEV, "source_environment": "dev", "target": STG, "target_environment": "stg",
            "digest": DIGEST, "purpose": "synthetic-app", "registry": "ecr",
            "steps": [["cosign", "verify", *v, DEV],
                      ["cosign", "verify-attestation", "--type", "cyclonedx", *v, DEV],
                      ["cosign", "copy", DEV, "111111111111.dkr.ecr.ca-central-1.amazonaws.com/demo-stg-ecr-synthetic-app"],
                      ["cosign", "verify", *v, STG],
                      ["cosign", "verify-attestation", "--type", "cyclonedx", *v, STG]]})

    def test_stg_to_prod(self):
        result = promote.plan(STG, "prod", "222222222222", "demo", IDENTITY)
        self.assertTrue(result["target"].startswith("222222222222.dkr.ecr.ca-central-1.amazonaws.com/demo-prod-ecr-synthetic-app@"))
        self.assertEqual(result["target"],
                         "222222222222.dkr.ecr.ca-central-1.amazonaws.com/demo-prod-ecr-synthetic-app@" + DIGEST)
        self.assertEqual((result["source_environment"], result["target_environment"], result["purpose"]),
                         ("stg", "prod", "synthetic-app"))

    def test_refusals(self):
        cases = [
            ((DEV, "prod", "222222222222", "demo", IDENTITY), "promotion_order:dev->prod"),          # skips STG
            ((STG, "stg", "111111111111", "demo", IDENTITY), "promotion_order:stg->stg"),           # same environment
            ((DEV.replace("@" + DIGEST, ":latest"), "stg", "111111111111", "demo", IDENTITY),
             "source_not_digest_pinned_environment_reference"),                                      # tag
            ((DEV, "stg", "111111111111", "other", IDENTITY), "project_mismatch"),                  # other project
            ((DEV, "stg", "11111111111", "demo", IDENTITY), "target_account"),                      # bad account
            ((DEV, "stg", "111111111111", "demo", IDENTITY.replace("refs/heads/main", "*")),
             "signature_identity"),                                                                  # wildcard identity
            ((DEV, "dev", "000000000000", "demo", IDENTITY), "target_environment_must_be_stg_or_prod"),  # not a target
            ((DEV, "stg", "111111111111", "demo", IDENTITY, "https://issuer.example.invalid"),
             "signature_identity"),                                                                  # other issuer
        ]
        for case, message in cases:
            with self.subTest(case=case):
                with self.assertRaises(promote.PromotionError) as caught:
                    promote.plan(*case)
                self.assertEqual(str(caught.exception), message)

    def test_execute_stops_on_failed_verification(self):
        """REL-12 (split): the pure plan keeps copy after the source checks; the current gate stops first."""
        result = promote.plan(DEV, "stg", "111111111111", "demo", IDENTITY)
        verbs = [s[1] for s in result["steps"]]
        self.assertEqual(verbs[:verbs.index("copy")], ["verify", "verify-attestation"])
        calls = []

        def run(step, check):
            calls.append(step[1])
            raise AssertionError("runner reached before the current gate")

        with mock.patch("subprocess.run", side_effect=AssertionError("subprocess")):
            with self.assertRaises(ValueError) as caught:
                promote.execute(SCOPED_DEV, run, **scoped_context())
        self.assertEqual(str(caught.exception), "CURRENT_SECURITY_OBSERVATION_REQUIRED")
        self.assertEqual(calls, [])  # nothing verified or copied without a current comparison


ART_DEV = "artifacts.example.invalid/demo-dev-docker-local/synthetic-app@" + DIGEST


class PromoteArtifactory(unittest.TestCase):
    """Pass 8: Artifactory references (written, not run)."""

    def test_dev_to_stg_same_host(self):
        result = promote.plan(ART_DEV, "stg", "", "demo", IDENTITY)
        self.assertEqual(result["registry"], "artifactory")
        self.assertEqual(result["target"], "artifacts.example.invalid/demo-stg-docker-local/synthetic-app@" + DIGEST)
        self.assertEqual([s[1] for s in result["steps"]],
                         ["verify", "verify-attestation", "copy", "verify", "verify-attestation"])
        self.assertEqual(result["steps"][2],
                         ["cosign", "copy", ART_DEV, "artifacts.example.invalid/demo-stg-docker-local/synthetic-app"])

    def test_ecr_result_names_registry(self):
        self.assertEqual(promote.plan(DEV, "stg", "111111111111", "demo", IDENTITY)["registry"], "ecr")

    def test_refusals(self):
        stg = ART_DEV.replace("-dev-", "-stg-")
        cases = [
            ((ART_DEV, "prod", "", "demo", IDENTITY), "promotion_order:dev->prod"),                 # skips STG
            ((stg, "stg", "", "demo", IDENTITY), "promotion_order:stg->stg"),                      # same environment
            ((ART_DEV.replace("@" + DIGEST, ":1.0.0"), "stg", "", "demo", IDENTITY),
             "source_not_digest_pinned_environment_reference"),                                     # tag
            ((ART_DEV, "stg", "", "other", IDENTITY), "project_mismatch"),                         # other project
            ((ART_DEV.replace("docker-local", "docker-remote"), "stg", "", "demo", IDENTITY),
             "source_not_digest_pinned_environment_reference"),                                     # not the local repository
            ((ART_DEV, "stg", "", "demo", IDENTITY, "https://issuer.example.invalid"), "signature_identity"),
        ]
        for case, message in cases:
            with self.subTest(case=case):
                with self.assertRaises(promote.PromotionError) as caught:
                    promote.plan(*case)
                self.assertEqual(str(caught.exception), message)


# Batch 12A fixtures (SA06 section 2): DEV 999999999999, STG 888888888888, PROD 777777777777.
ACCOUNTS = {"dev": "999999999999", "stg": "888888888888", "prod": "777777777777"}
D1 = "sha256:" + "1" * 64
T = datetime(2026, 12, 1, 12, 10, tzinfo=timezone.utc)
JFROG_HOST = "artifacts.example.invalid"
OR = {"apm": "cloudwatch_application_signals", "log_analytics": "unselected", "gitops": "eks_argocd_capability",
      "artifact_registry": "amazon_ecr", "event_streaming": "amazon_msk", "metrics_storage": "self_managed_prometheus",
      "visualization": "self_managed_grafana", "secrets_management": "aws_secrets_manager",
      "relational_database": "rds_postgresql", "ai_search": "unselected", "siem": "unselected"}
AND = {"opentelemetry_adot": True, "prometheus_collector": True, "kustomize": False, "sonarqube": False,
       "trivy": True, "pagerduty": False}
OPT = {"vault_dynamic_credentials": False, "solarwinds_observability": False, "bmc_helix": False}
BLOCKERS = ["B10_TRUSTED_SELECTION_PENDING", "B11_REGISTRY_AUTH_PENDING", "Q3_ACTIVATION_PENDING"]


def HC(value):
    raw = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def make_scope(environment, **changes):
    scope = {"project": "demo", "environment": environment, "partition": "aws",
             "account_id": ACCOUNTS[environment], "region": "ca-central-1"}
    scope.update(changes)
    return scope


def reference(environment, registry="amazon_ecr", **and_changes):
    return {"cloud_provider": "aws", "scope": make_scope(environment),
            "selection": {"interface_version": 1, "environment": environment,
                          "or": dict(OR, artifact_registry=registry), "and": dict(AND, **and_changes),
                          "optional": dict(OPT), "sha256": "b" * 64}}


def ecr_repo(environment, purpose="synthetic-app"):
    return "{}.dkr.ecr.ca-central-1.amazonaws.com/demo-{}-ecr-{}".format(ACCOUNTS[environment], environment, purpose)


def jfrog_repo(environment, purpose="synthetic-app"):
    return "{}/demo-{}-docker-local/{}".format(JFROG_HOST, environment, purpose)


SCOPED_DEV = ecr_repo("dev") + "@" + D1


def scoped_context(source="dev", target="stg", registry="amazon_ecr", **changes):
    context = dict(source_reference=reference(source, registry), source_scope=make_scope(source),
                   target_reference=reference(target, registry), target_scope=make_scope(target),
                   purpose="synthetic-app", signature_identity=IDENTITY)
    if registry == "jfrog_artifactory":
        context["artifactory_host"] = JFROG_HOST
    context.update(changes)
    return context


def scoped_steps(source_ref, target_ref, target_repository):
    v = verify_args()
    return [["cosign", "verify", *v, source_ref],
            ["cosign", "verify-attestation", "--type", "cyclonedx", *v, source_ref],
            ["cosign", "verify-attestation", "--type", "vuln", *v, source_ref],
            ["cosign", "copy", source_ref, target_repository],
            ["cosign", "verify", *v, target_ref],
            ["cosign", "verify-attestation", "--type", "cyclonedx", *v, target_ref],
            ["cosign", "verify-attestation", "--type", "vuln", *v, target_ref]]


def observation(approval, evidence, profile_bytes=b'{"schema_version":1}'):
    context = b"{}"
    return {"context_bytes": context, "context_digest": hashlib.sha256(context).hexdigest(), "envelopes": {"E104": b"{}"},
            "producer_snapshot_bytes": b"{}", "consumer_commit": "a" * 40, "consumer_tree": "b" * 40,
            "operation_approval_ref": approval, "operation_evidence_refs": [evidence], "observed_inputs": {},
            "profile_bytes": profile_bytes, "profile_approval_ref": "APR-PROFILE-" + approval[-1],
            "profile_evidence_refs": ["EV-PROFILE-" + approval[-1]]}


class ScopedPromotion(unittest.TestCase):
    """Batch 12A REL-07/11/12 (A03 part): scoped plan, disjoint roles and the gate before the runner."""

    def setUp(self):
        self.violations = []
        for target in ("subprocess.run", "subprocess.Popen", "subprocess.check_output",
                       "socket.create_connection", "urllib.request.urlopen"):
            patcher = mock.patch(target, side_effect=lambda *a, _t=target, **k: self.violations.append(_t))
            patcher.start()
            self.addCleanup(patcher.stop)
        self.addCleanup(lambda: self.assertEqual(self.violations, []))

    def assertCode(self, code, call, *args, **kwargs):
        with self.assertRaises(ValueError) as caught:
            call(*args, **kwargs)
        self.assertEqual(str(caught.exception), code)

    def test_exact_signature_steps(self):
        for case, source, target in (("dev_stg", "dev", "stg"), ("stg_prod", "stg", "prod")):
            with self.subTest(case_id="REL-11.ecr." + case):
                src, dst = ecr_repo(source) + "@" + D1, ecr_repo(target) + "@" + D1
                result = promote.plan_scoped(src, **scoped_context(source, target))
                self.assertEqual(result, {
                    "source": src, "source_environment": source, "target": dst, "target_environment": target,
                    "digest": D1, "purpose": "synthetic-app", "registry": "ecr", "status": "BLOCKED",
                    "activation_permitted": False, "steps": scoped_steps(src, dst, ecr_repo(target)),
                    "blockers": BLOCKERS})
                self.assertIs(result["activation_permitted"], False)
        with self.subTest(case_id="REL-11.artifactory.dev_stg"):
            src, dst = jfrog_repo("dev") + "@" + D1, jfrog_repo("stg") + "@" + D1
            result = promote.plan_scoped(src, **scoped_context(registry="jfrog_artifactory"))
            self.assertEqual(result, {
                "source": src, "source_environment": "dev", "target": dst, "target_environment": "stg",
                "digest": D1, "purpose": "synthetic-app", "registry": "artifactory", "status": "BLOCKED",
                "activation_permitted": False, "steps": scoped_steps(src, dst, jfrog_repo("stg")),
                "blockers": BLOCKERS})
        with self.subTest(case_id="REL-07.blockers_union"):
            context = scoped_context(target_reference=reference("stg", trivy=False))
            self.assertEqual(promote.plan_scoped(SCOPED_DEV, **context)["blockers"],
                             sorted(BLOCKERS + ["SECURITY_SCAN_REQUIRED"]))
        refusals = {
            "registry_differs": (SCOPED_DEV, dict(target_reference=reference("stg", "jfrog_artifactory"),
                                                  artifactory_host=JFROG_HOST), "PROMOTION_SCOPE"),
            "skips_stg": (SCOPED_DEV, dict(target_reference=reference("prod"), target_scope=make_scope("prod")),
                          "PROMOTION_SCOPE"),
            "same_environment": (SCOPED_DEV, dict(target_reference=reference("dev"), target_scope=make_scope("dev")),
                                 "PROMOTION_SCOPE"),
            "other_purpose": (SCOPED_DEV, dict(purpose="dbt"), "APPLICATION_REFERENCE_MISMATCH"),
            "dbt_digest_reused": (ecr_repo("dev", "dbt") + "@" + D1, {}, "APPLICATION_REFERENCE_MISMATCH"),
            "source_from_stg_repository": (ecr_repo("stg") + "@" + D1, {}, "APPLICATION_REFERENCE_MISMATCH"),
            "target_account": (SCOPED_DEV, dict(target_scope=make_scope("stg", account_id="666666666666")),
                               "INVALID_SCOPE"),
            "target_region": (SCOPED_DEV, dict(target_scope=make_scope("stg", region="us-east-1")), "INVALID_SCOPE"),
        }
        for case, (source_ref, changes, code) in refusals.items():
            with self.subTest(case_id="REL-07.refused." + case):
                self.assertCode(code, promote.plan_scoped, source_ref, **scoped_context(**changes))

    def test_order_and_disjoint_roles(self):
        context = scoped_context()
        result = promote.plan_scoped(SCOPED_DEV, **context)
        target_ref = ecr_repo("stg") + "@" + D1
        shared = dict(registry="ecr", gitops="eks_argocd_capability", artifactory_host=None,
                      source_scope=make_scope("dev"), target_scope=make_scope("stg"), source_ref=SCOPED_DEV,
                      target_ref=target_ref, artifact_digest=D1, signature_identity=IDENTITY, issuer=ISSUER,
                      plan_sha256=HC(scoped_steps(SCOPED_DEV, target_ref, ecr_repo("stg"))))
        documents = ({"DOC-SOURCE-1": b"source"}, {"DOC-TARGET-1": b"target"})
        with self.subTest(case_id="REL-07.requests"):
            plan, requests = promote._requests(SCOPED_DEV, context, None, None, None, *documents)
            self.assertEqual(plan, result)
            self.assertEqual(requests, [
                dict(reference=reference("dev"), expected_scope=make_scope("dev"), operation="promotion-source",
                     app="sample-api", purpose="synthetic-app", operation_inputs=shared, observation=None, now=None,
                     evidence_documents=documents[0]),
                dict(reference=reference("stg"), expected_scope=make_scope("stg"), operation="promotion-target",
                     app="sample-api", purpose="synthetic-app", operation_inputs=shared, observation=None, now=None,
                     evidence_documents=documents[1])])
        reuse = {
            "evidence_document": dict(documents=({"DOC-1": b"a"}, {"DOC-1": b"a"})),
            "operation_approval": dict(observations=(observation("APR-OP-1", "EV-OP-1"),
                                                     observation("APR-OP-1", "EV-OP-2"))),
            "operation_evidence": dict(observations=(observation("APR-OP-1", "EV-OP-1"),
                                                     observation("APR-OP-2", "EV-OP-1"))),
        }
        for case, changes in reuse.items():
            observations = changes.get("observations", (None, None))
            docs = changes.get("documents", (None, None))
            with self.subTest(case_id="REL-07.reuse." + case):
                self.assertCode("PROMOTION_EVIDENCE_REUSE", promote._requests, SCOPED_DEV, context,
                                *observations, None, *docs)
                self.assertEqual(promote.inspect_promotion(
                    SCOPED_DEV, source_observation=observations[0], target_observation=observations[1],
                    source_documents=docs[0], target_documents=docs[1], **context),
                    {"status": "BLOCKED", "activation_permitted": False, "blockers": []})
        with self.subTest(case_id="REL-07.inspect.prefilter"):
            self.assertEqual(promote.inspect_promotion(SCOPED_DEV, **scoped_context(purpose="dbt")),
                             {"status": "BLOCKED", "activation_permitted": False, "blockers": []})
        with self.subTest(case_id="REL-07.inspect.no_observation"):
            self.assertEqual(promote.inspect_promotion(SCOPED_DEV, **context),
                             {"status": "BLOCKED", "activation_permitted": False, "blockers": []})
        with self.subTest(case_id="REL-07.inspect.dev_compares_stg_does_not"):
            with mock.patch.object(sc, "_compare", wraps=sc._compare) as compare:
                result = promote.inspect_promotion(
                    SCOPED_DEV, source_observation=observation("APR-OP-1", "EV-OP-1"),
                    target_observation=observation("APR-OP-2", "EV-OP-2"), now=T, **context)
            self.assertEqual(result, {"status": "BLOCKED", "activation_permitted": False, "blockers": []})
            self.assertEqual([call.args[2] for call in compare.call_args_list], ["promotion-source"])

    def test_execute_denies_before_runner(self):
        calls = []

        def run(step, check):
            calls.append(step)
            raise AssertionError("runner reached before the current gate")

        context = scoped_context()
        with self.subTest(case_id="REL-12.no_observation"):
            with mock.patch.object(sc, "require_trusted_selection", wraps=sc.require_trusted_selection) as gate:
                self.assertCode("CURRENT_SECURITY_OBSERVATION_REQUIRED", promote.execute, SCOPED_DEV, run, **context)
            self.assertEqual([c.kwargs["operation"] for c in gate.call_args_list],
                             ["promotion-source", "promotion-target"])
        with self.subTest(case_id="REL-12.profile_only"):
            self.assertCode("CURRENT_SECURITY_OBSERVATION_REQUIRED", promote.execute, SCOPED_DEV, run,
                            source_observation=observation("APR-OP-1", "EV-OP-1"),
                            target_observation=observation("APR-OP-2", "EV-OP-2"), **context)
        with self.subTest(case_id="REL-12.unbound_profile"):
            self.assertCode("OPERATION_SELECTION_REFUSED", promote.execute, SCOPED_DEV, run,
                            source_observation=observation("APR-OP-1", "EV-OP-1", b"not json"),
                            target_observation=observation("APR-OP-2", "EV-OP-2", b"not json"), **context)
        with self.subTest(case_id="REL-12.dev_compare_without_bound_context"):
            self.assertCode("OPERATION_SELECTION_REFUSED", promote.execute, SCOPED_DEV, run,
                            source_observation=observation("APR-OP-1", "EV-OP-1"),
                            target_observation=observation("APR-OP-2", "EV-OP-2"),
                            now=T, **context)
        with self.subTest(case_id="REL-12.evidence_reuse"):
            self.assertCode("PROMOTION_EVIDENCE_REUSE", promote.execute, SCOPED_DEV, run,
                            source_documents={"DOC-1": b"a"}, target_documents={"DOC-1": b"a"}, **context)
        with self.subTest(case_id="REL-12.reference"):
            self.assertCode("APPLICATION_REFERENCE_MISMATCH", promote.execute, ecr_repo("stg") + "@" + D1, run,
                            **context)
        self.assertEqual(calls, [])


if __name__ == "__main__":
    unittest.main()
