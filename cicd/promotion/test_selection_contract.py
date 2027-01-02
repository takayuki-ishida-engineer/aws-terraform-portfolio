"""Batch 12A N05: selection, operation comparison, E060 binding and Flux ownership (SA06; written, not run).

Fixtures are fixed literals (SA06 section 2): DEV scope demo/999999999999/ca-central-1,
STG 888888888888 and PROD 777777777777 only for pure plans, T = 2026-12-01T12:10:00Z,
C = "a" * 40 / T1 = "b" * 40 as synthetic consumer commit/tree and a separate producer
pair. Expected values are written here, never taken from the code under test. Every
subprocess, socket and URL opener is a forbidden boundary; the readers get fake read
adapters only. No guard, binder, validator or selection is replaced by a success mock:
spies use wraps= and only count which layer was reached.

Implemented (trace IDs in subTest case_id): PY-SEL-01..22, PY-SEL-S01..S08, PY-X01..X15,
REL-01..06, REL-09..11, ARGO-01, ARGO-03, ARGO-04, FLX-01..04.
Split, negative or lower-layer part only (Owner decision 3.1 / 3.10):
- REL-07: artifact receipt comparison (_artifact_security) and promotion inputs; DEV reaches
  the comparison, STG never compares. A positive full current comparison is not constructed.
- REL-12: see cicd/promotion/test_promote.py (pure plan and gate before the runner).
- ARGO-02: _bound_payload binding of E055/E057/E058/E059/E060 only. The inline E060 reader
  checks (generation type, producer != reader, expiry, namespace, duplicate projects, foreign
  ARN) run only after a real bound handoff bundle and are held with the authenticity positive.
Not constructed (SA06 sections 4.4 and 8, reported, not PASS): positive full v2/v3/v4,
build-v1 and bootstrap-v1 comparisons through inspect_operation, a positive bound handoff
bundle (E117/E118/E119/E135 binder rules), and the image-deploy DIRECT_HELM_REFUSED result.
Tests: NOT EXECUTED / Runtime: NOT VERIFIED / Activation: BLOCKED.
"""
import contextlib
import copy
import hashlib
import importlib.util
import io
import json
import re
import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
import selection_contract as sc  # noqa: E402
import release_lock as rl  # noqa: E402

ACCOUNTS = {"dev": "999999999999", "stg": "888888888888", "prod": "777777777777"}
OR = {"apm": "cloudwatch_application_signals", "log_analytics": "unselected", "gitops": "eks_argocd_capability",
      "artifact_registry": "amazon_ecr", "event_streaming": "amazon_msk", "metrics_storage": "self_managed_prometheus",
      "visualization": "self_managed_grafana", "secrets_management": "aws_secrets_manager",
      "relational_database": "rds_postgresql", "ai_search": "unselected", "siem": "unselected"}
AND = {"opentelemetry_adot": True, "prometheus_collector": True, "kustomize": False, "sonarqube": False,
       "trivy": True, "pagerduty": False}
OPT = {"vault_dynamic_credentials": False, "solarwinds_observability": False, "bmc_helix": False}
BASE_BLOCKERS = {"B10_TRUSTED_SELECTION_PENDING", "Q3_ACTIVATION_PENDING"}
T = datetime(2026, 12, 1, 12, 10, tzinfo=timezone.utc)
D1 = "sha256:" + "1" * 64
C, T1 = "a" * 40, "b" * 40
PC, PT = "c" * 40, "d" * 40
IDENTITY = "https://github.com/owner/repo/.github/workflows/image-supply-chain.yml@refs/heads/main"
ISSUER = "https://token.actions.githubusercontent.com"
JFROG_HOST = "artifacts.example.invalid"
ARN = "arn:aws:eks:ca-central-1:999999999999:cluster/demo-dev-eks"
CAPABILITY_ARN = ("arn:aws:eks:ca-central-1:999999999999:capability/demo-dev-eks/argocd/demo/"
                  "12345678-1234-4234-8234-123456789abc")
PROFILE_REQUIRED = {"status": "BLOCKED", "activation_permitted": False,
                    "reason": "SELECTION_PROFILE_OBSERVATION_REQUIRED"}
OBSERVATION_REQUIRED = {"status": "BLOCKED", "activation_permitted": False,
                        "reason": "OPERATION_OBSERVATION_REQUIRED"}
REFUSED = "OPERATION_SELECTION_REFUSED"


def canon(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode("utf-8")


def H(raw):
    return hashlib.sha256(raw).hexdigest()


def HC(value):
    return H(canon(value))


def make_scope(environment="dev", **changes):
    scope = {"project": "demo", "environment": environment, "partition": "aws",
             "account_id": ACCOUNTS[environment], "region": "ca-central-1"}
    scope.update(changes)
    return scope


def reference(environment="dev", changes=None):
    groups = {"or": dict(OR), "and": dict(AND), "optional": dict(OPT)}
    for group, values in (changes or {}).items():
        groups[group].update(values)
    return {"cloud_provider": "aws", "scope": make_scope(environment),
            "selection": {"interface_version": 1, "environment": environment, **groups, "sha256": "b" * 64}}


def app_repo(registry, purpose, environment="dev"):
    if registry == "ecr":
        return "{}.dkr.ecr.ca-central-1.amazonaws.com/demo-{}-ecr-{}".format(ACCOUNTS[environment], environment, purpose)
    return "{}/demo-{}-docker-local/{}".format(JFROG_HOST, environment, purpose)


def expected_projection(ref, extra=()):
    selection = ref["selection"]
    return dict(schema_version=1, status="BLOCKED", activation_permitted=False, reference=ref,
                registry={"amazon_ecr": "ecr", "jfrog_artifactory": "artifactory"}[selection["or"]["artifact_registry"]],
                gitops=selection["or"]["gitops"], capabilities=selection["and"], optional=selection["optional"],
                blockers=sorted(BASE_BLOCKERS | set(extra)), **selection["and"])


def load(name, relative):
    spec = importlib.util.spec_from_file_location(name, ROOT / relative)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class Guarded(unittest.TestCase):
    """Every external boundary fails the test; nothing here may run a command or open a socket."""

    def setUp(self):
        self.violations = []

        def forbidden(name):
            def call(*args, **kwargs):
                self.violations.append(name)
                raise AssertionError("forbidden boundary: " + name)
            return call

        for target in ("subprocess.run", "subprocess.Popen", "subprocess.check_output",
                       "socket.create_connection", "urllib.request.urlopen"):
            patcher = mock.patch(target, side_effect=forbidden(target))
            patcher.start()
            self.addCleanup(patcher.stop)
        self.addCleanup(lambda: self.assertEqual(self.violations, []))

    def assertCode(self, code, call, *args, **kwargs):
        with self.assertRaises(ValueError) as caught:
            call(*args, **kwargs)
        self.assertEqual(str(caught.exception), code)


# --------------------------------------------------------------------------- selection

LEGAL = (
    ("PY-SEL-01", "or", "apm", ("cloudwatch_application_signals", "datadog", "dynatrace", "new_relic",
                               "splunk_observability_cloud", "splunk_appdynamics")),
    ("PY-SEL-02", "or", "log_analytics", ("unselected", "amazon_opensearch", "elastic_stack", "splunk")),
    ("PY-SEL-03", "or", "gitops", ("eks_argocd_capability", "flux_cd")),
    ("PY-SEL-04", "or", "artifact_registry", ("amazon_ecr", "jfrog_artifactory")),
    ("PY-SEL-05", "or", "event_streaming", ("amazon_msk", "self_managed_kafka")),
    ("PY-SEL-06", "or", "metrics_storage", ("amazon_managed_prometheus", "self_managed_prometheus")),
    ("PY-SEL-07", "or", "visualization", ("self_managed_grafana", "amazon_managed_grafana")),
    ("PY-SEL-08", "or", "secrets_management", ("aws_secrets_manager", "hashicorp_vault")),
    ("PY-SEL-09", "or", "relational_database", ("rds_postgresql", "aurora_postgresql")),
    ("PY-SEL-10", "or", "ai_search", ("unselected", "amazon_opensearch_service", "elasticsearch")),
    ("PY-SEL-11", "or", "siem", ("unselected", "splunk_enterprise_security", "elastic_security",
                                "sumo_logic_cloud_siem", "datadog_cloud_siem")),
    ("PY-SEL-12", "and", "opentelemetry_adot", (True, False)),
    ("PY-SEL-13", "and", "prometheus_collector", (True, False)),
    ("PY-SEL-14", "and", "kustomize", (True, False)),
    ("PY-SEL-15", "and", "sonarqube", (True, False)),
    ("PY-SEL-16", "and", "trivy", (True, False)),
    ("PY-SEL-17", "and", "pagerduty", (True, False)),
    ("PY-SEL-18", "optional", "vault_dynamic_credentials", (True, False)),
    ("PY-SEL-19", "optional", "solarwinds_observability", (True, False)),
    ("PY-SEL-20", "optional", "bmc_helix", (True, False)),
)
# A dependent value is set explicitly beforehand (collector off -> AMP + ADOT, dynamic -> Vault).
DEPENDS = {("and", "prometheus_collector", False): {"or": {"metrics_storage": "amazon_managed_prometheus"}},
           ("optional", "vault_dynamic_credentials", True): {"or": {"secrets_management": "hashicorp_vault"}}}
EXTRA = {("or", "gitops", "flux_cd"): {"KUSTOMIZE_REQUIRED", "O05_PENDING"},
         ("or", "visualization", "amazon_managed_grafana"): {"MANAGED_GRAFANA_METRICS_CONTEXT_REQUIRED"},
         ("and", "prometheus_collector", False): {"AMP_COLLECTOR_CONTEXT_REQUIRED"},
         ("and", "trivy", False): {"SECURITY_SCAN_REQUIRED"}}


class ProdRegistryWitness(Guarded):
    def test_w4_registry_engine_matrix(self):
        # Fixed synthetic test vectors, not repository or production evidence.
        for lane, reg, stopped in (("amazon_ecr", "ecr", True),
                                   ("jfrog_artifactory", "artifactory", False)):
            for engine in ("eks_argocd_capability", "flux_cd"):
                with self.subTest(lane=lane, engine=engine):
                    ref = reference("prod", {"or": {"artifact_registry": lane, "gitops": engine}})
                    scope = make_scope("prod")
                    binding = dict(scope=scope, registry=reg, gitops=engine,
                                   selection_sha256="b"*64, commit="a"*40, tree="b"*40,
                                   cluster_uid="fixture-cluster", mirror_sha256="9"*64,
                                   profile_sha256="8"*64)
                    app = "demo-signed-application-images"
                    mesh = "demo-mirrored-mesh-images"
                    app_hash = ("1" if reg == "ecr" else "2") * 64
                    e = {"binding": binding, "policies": {app: app_hash, mesh: "3"*64}}
                    rows = [
                        dict(gvk="policy.sigstore.dev/v1beta1/ClusterImagePolicy",
                             namespace=None, uid="fixture-app", name=app, spec_sha256=app_hash),
                        dict(gvk="policy.sigstore.dev/v1beta1/ClusterImagePolicy",
                             namespace=None, uid="fixture-mesh", name=mesh, spec_sha256="3"*64),
                    ]
                    o = {"binding": copy.deepcopy(binding), "policies": rows,
                         "refresher": dict(gvk="batch/v1/CronJob", name="registry-pull-refresher",
                                           namespace="demo-registry-auth", uid="fixture-job",
                                           suspend=stopped)}
                    self.assertIsNone(sc.compare_registry_witness(ref, scope, e, o))
                    for field, change, error in (
                        ("policies", [rows[0], rows[0]], "WITNESS_POLICY_ID"),
                        ("policies", [rows[1]], "WITNESS_POLICY_SET"),
                        ("policies", [dict(rows[0], spec_sha256="0"*64), rows[1]], "WITNESS_POLICY_SPEC"),
                        ("policies", [dict(rows[0], namespace="demo-app"), rows[1]], "WITNESS_POLICY_ID"),
                        ("refresher", dict(o["refresher"], suspend=not stopped), "WITNESS_REFRESHER"),
                        ("refresher", dict(o["refresher"], suspend=int(stopped)), "WITNESS_REFRESHER"),
                        ("binding", dict(binding, cluster_uid="other"), "WITNESS_BINDING"),
                    ):
                        with self.assertRaisesRegex(ValueError, error):
                            sc.compare_registry_witness(ref, scope, e, {**o, field: change})


class SelectionShape(Guarded):
    def test_literal_axes(self):
        for case, group, key, values in LEGAL:
            for value in values:
                with self.subTest(case_id="{}.{}={}".format(case, key, value)):
                    changes = copy.deepcopy(DEPENDS.get((group, key, value), {}))
                    changes.setdefault(group, {})[key] = value
                    ref = reference(changes=changes)
                    loaded = sc.load_selection_reference(json.dumps(ref).encode("utf-8"), expected_scope=make_scope())
                    self.assertEqual(loaded, ref)
                    self.assertIs(sc.validate_selection_reference(loaded, expected_scope=make_scope()), loaded)
                    self.assertEqual(sc.project_selection(loaded, expected_scope=make_scope()),
                                     expected_projection(ref, EXTRA.get((group, key, value), ())))
            with self.subTest(case_id=case + ".refused"):
                bad = "not_a_" + key if group == "or" else 1
                raw = json.dumps(reference(changes={group: {key: bad}}))
                self.assertCode("INVALID_SELECTION", sc.load_selection_reference, raw, expected_scope=make_scope())
        with self.subTest(case_id="PY-SEL-21.cosign_is_context"):
            ref = reference()
            ref["selection"]["or"]["cosign"] = "sigstore"
            self.assertCode("INVALID_SELECTION", sc.validate_selection_reference, ref, expected_scope=make_scope())
        with self.subTest(case_id="PY-SEL-22.codebuild_is_context"):
            ref = reference()
            ref["selection"]["and"]["codebuild"] = True
            self.assertCode("INVALID_SELECTION", sc.validate_selection_reference, ref, expected_scope=make_scope())

    def test_strict_document(self):
        validate = sc.validate_selection_reference
        for name, field, value in (("account", "account_id", "111111111111"), ("region", "region", "us-east-1"),
                                   ("partition", "partition", "aws-cn"), ("environment", "environment", "stg"),
                                   ("empty_project", "project", "")):
            with self.subTest(case_id="PY-SEL-S01." + name):
                ref = reference()
                ref["scope"][field] = value
                self.assertCode("INVALID_SCOPE", validate, ref, expected_scope=make_scope())
        for project in ("Demo", "awsdemo", "demo_x"):
            with self.subTest(case_id="PY-SEL-S01.project_format." + project):
                ref = reference()
                ref["scope"]["project"] = project
                self.assertCode("INVALID_SCOPE", validate, ref, expected_scope=make_scope(project=project))
        mutations = {
            "top_unknown": lambda r: r.update(owner="me"),
            "top_missing": lambda r: r.pop("selection"),
            "selection_unknown": lambda r: r["selection"].update(extra=1),
            "scope_missing": lambda r: r["scope"].pop("region"),
            "and_missing": lambda r: r["selection"]["and"].pop("trivy"),
        }
        for name, mutate in mutations.items():
            with self.subTest(case_id="PY-SEL-S02." + name):
                ref = reference()
                mutate(ref)
                self.assertCode("INVALID_SELECTION", validate, ref, expected_scope=make_scope())
        for case, path, value in (("PY-SEL-S03.interface_bool", "interface_version", True),
                                  ("PY-SEL-S03.interface_two", "interface_version", 2),
                                  ("PY-SEL-S04.hash_upper", "sha256", "B" * 64),
                                  ("PY-SEL-S04.hash_short", "sha256", "b" * 63),
                                  ("PY-SEL-S05.body_environment", "environment", "stg")):
            with self.subTest(case_id=case):
                ref = reference()
                ref["selection"][path] = value
                self.assertCode("INVALID_SELECTION", validate, ref, expected_scope=make_scope())
        text = json.dumps(reference())
        for case, old, new in (("PY-SEL-S06.duplicate_key", '"cloud_provider": "aws"',
                                '"cloud_provider": "aws", "cloud_provider": "aws"'),
                               ("PY-SEL-S07.nan", '"interface_version": 1', '"interface_version": NaN'),
                               ("PY-SEL-S07.infinity", '"interface_version": 1', '"interface_version": Infinity'),
                               ("PY-SEL-S07.float", '"interface_version": 1', '"interface_version": 1.0')):
            with self.subTest(case_id=case):
                self.assertEqual(text.count(old), 1)
                self.assertCode("INVALID_SELECTION_JSON", sc.load_selection_reference, text.replace(old, new),
                                expected_scope=make_scope())
        with self.subTest(case_id="PY-SEL-S08.size"):
            raw = text.encode("utf-8")
            at_limit = raw + b" " * (65536 - len(raw))
            self.assertEqual(sc.load_selection_reference(at_limit, expected_scope=make_scope()), reference())
            self.assertCode("INVALID_PAYLOAD_SIZE", sc.load_selection_reference, at_limit + b" ",
                            expected_scope=make_scope())
            self.assertCode("INVALID_PAYLOAD_SIZE", sc.load_selection_reference, (at_limit + b" ").decode("utf-8"),
                            expected_scope=make_scope())

    def test_repository_purpose_registry(self):
        """REL-06."""
        ecr, jfrog = reference(), reference(changes={"or": {"artifact_registry": "jfrog_artifactory"}})
        for purpose in ("synthetic-app", "dbt"):
            for registry, ref, host in (("ecr", ecr, None), ("artifactory", jfrog, JFROG_HOST)):
                with self.subTest(case_id="REL-06.{}.{}".format(registry, purpose)):
                    repo = app_repo(registry, purpose)
                    self.assertEqual(sc.application_repository(reference=ref, expected_scope=make_scope(),
                                                               purpose=purpose, artifactory_host=host), repo)
                    image = repo + "@" + D1
                    self.assertEqual(sc.assert_application_reference(image, reference=ref, expected_scope=make_scope(),
                                                                     purpose=purpose, artifactory_host=host), image)
                    other = "dbt" if purpose == "synthetic-app" else "synthetic-app"
                    variants = {
                        "project": image.replace("/demo-dev-", "/other-dev-"),
                        "environment": image.replace("-dev-", "-stg-"),
                        "purpose": app_repo(registry, other) + "@" + D1,
                        "tag": repo + ":1.0.0",
                        "upper_digest": repo + "@sha256:" + "A" * 64,
                        "missing_digest": repo,
                    }
                    if registry == "ecr":
                        variants["account"] = image.replace("999999999999", "888888888888")
                    else:
                        variants["host"] = image.replace(JFROG_HOST, "mirror.example.invalid")
                    for name, value in variants.items():
                        with self.subTest(case_id="REL-06.{}.{}.{}".format(registry, purpose, name)):
                            self.assertCode("APPLICATION_REFERENCE_MISMATCH", sc.assert_application_reference, value,
                                            reference=ref, expected_scope=make_scope(), purpose=purpose,
                                            artifactory_host=host)
        with self.subTest(case_id="REL-06.ecr_ignores_host"):
            self.assertEqual(sc.application_repository(reference=ecr, expected_scope=make_scope(), purpose="dbt",
                                                       artifactory_host=JFROG_HOST), app_repo("ecr", "dbt"))
        for host in (None, "Artifacts.example.invalid", "artifacts", "-bad.example.invalid"):
            with self.subTest(case_id="REL-06.host." + str(host)):
                self.assertCode("APPROVED_HOST_REQUIRED", sc.application_repository, reference=jfrog,
                                expected_scope=make_scope(), purpose="dbt", artifactory_host=host)
        with self.subTest(case_id="REL-06.unknown_purpose"):
            self.assertCode("INVALID_PURPOSE", sc.application_repository, reference=ecr, expected_scope=make_scope(),
                            purpose="mirror")


class SelectionCross(Guarded):
    def project(self, changes, environment="dev"):
        return sc.project_selection(reference(environment, changes), expected_scope=make_scope(environment))

    def test_pairwise_projection(self):
        validate = sc.validate_selection_reference
        with self.subTest(id="PY-X01"):
            changes = {"or": {"metrics_storage": "amazon_managed_prometheus"}, "and": {"prometheus_collector": False}}
            self.assertEqual(self.project(changes), expected_projection(reference(changes=changes),
                                                                        {"AMP_COLLECTOR_CONTEXT_REQUIRED"}))
            no_adot = copy.deepcopy(changes)
            no_adot["and"]["opentelemetry_adot"] = False
            self.assertCode("METRICS_DEPENDENCY", validate, reference(changes=no_adot), expected_scope=make_scope())
            self.assertCode("METRICS_DEPENDENCY", validate, reference(changes={"and": {"prometheus_collector": False}}),
                            expected_scope=make_scope())
        with self.subTest(id="PY-X02"):
            for metrics in ("amazon_managed_prometheus", "self_managed_prometheus"):
                for visual in ("self_managed_grafana", "amazon_managed_grafana"):
                    changes = {"or": {"metrics_storage": metrics, "visualization": visual}}
                    extra = ({"MANAGED_GRAFANA_METRICS_CONTEXT_REQUIRED"}
                             if (metrics, visual) == ("self_managed_prometheus", "amazon_managed_grafana") else set())
                    self.assertEqual(self.project(changes)["blockers"], sorted(BASE_BLOCKERS | extra))
        with self.subTest(id="PY-X03"):
            for backend in ("aws_secrets_manager", "hashicorp_vault"):
                for dynamic in (False, True):
                    ref = reference(changes={"or": {"secrets_management": backend},
                                             "optional": {"vault_dynamic_credentials": dynamic}})
                    if backend == "aws_secrets_manager" and dynamic:
                        self.assertCode("VAULT_REQUIRED", validate, ref, expected_scope=make_scope())
                    else:
                        self.assertIs(validate(ref, expected_scope=make_scope()), ref)
            vault = reference(changes={"or": {"secrets_management": "hashicorp_vault"}})["selection"]
            dynamic = reference(changes={"or": {"secrets_management": "hashicorp_vault"},
                                         "optional": {"vault_dynamic_credentials": True}})["selection"]
            base = reference()["selection"]
            self.assertEqual(rl.component_paths("sample-api", base, False),
                             ["components/secrets-aws", "components/metrics", "components/tracing"])
            self.assertEqual(rl.component_paths("sample-api", vault, False),
                             ["components/secrets-vault", "components/metrics", "components/tracing"])
            self.assertEqual(rl.component_paths("sample-api", base, True),
                             ["components/secrets-aws", "components/metrics", "components/tracing",
                              "components/database-iam"])
            self.assertEqual(rl.component_paths("sample-api", dynamic, True),
                             ["components/secrets-vault", "components/metrics", "components/tracing",
                              "components/database-vault"])
            self.assertEqual(rl.component_paths("data-workloads", base, False), [])
            self.assertCode("DATABASE_CONTEXT", rl.component_paths, "data-workloads", base, True)
        with self.subTest(id="PY-X04"):
            for registry, changes, host in (("ecr", {}, None),
                                            ("artifactory", {"or": {"artifact_registry": "jfrog_artifactory"}}, JFROG_HOST)):
                ref = reference(changes=changes)
                for purpose in ("synthetic-app", "dbt"):
                    self.assertEqual(sc.application_repository(reference=ref, expected_scope=make_scope(),
                                                               purpose=purpose, artifactory_host=host),
                                     app_repo(registry, purpose))
                mirror = (app_repo(registry, "synthetic-app").rsplit("/", 1)[0] + "/demo-dev-mirror-istio@" + D1)
                self.assertCode("APPLICATION_REFERENCE_MISMATCH", sc.assert_application_reference, mirror,
                                reference=ref, expected_scope=make_scope(), purpose="synthetic-app",
                                artifactory_host=host)
        with self.subTest(id="PY-X05"):
            flux = {"or": {"gitops": "flux_cd"}}
            self.assertEqual(self.project(flux), expected_projection(reference(changes=flux),
                                                                     {"KUSTOMIZE_REQUIRED", "O05_PENDING"}))
            self.assertIs(self.project({})["kustomize"], False)
            for changes, app, purpose, expected in (
                    (flux, "data-workloads", "dbt", None),
                    ({}, "sample-api", "synthetic-app", None),
                    ({}, "data-workloads", "dbt", OBSERVATION_REQUIRED)):
                call = (sc.inspect_operation, reference(changes=changes))
                kwargs = dict(expected_scope=make_scope(), operation="release-render", app=app, purpose=purpose,
                              operation_inputs=None)
                if expected is None:
                    self.assertCode(REFUSED, *call, **kwargs)
                else:
                    self.assertEqual(call[0](call[1], **kwargs), expected)
        with self.subTest(id="PY-X06"):
            for apm, siem, agent, datadog_siem in (("datadog", "unselected", True, False),
                                                   ("cloudwatch_application_signals", "datadog_cloud_siem", False, True),
                                                   ("datadog", "datadog_cloud_siem", True, True),
                                                   ("cloudwatch_application_signals", "unselected", False, False)):
                selection = reference(changes={"or": {"apm": apm, "siem": siem}, "and": {"kustomize": True}})["selection"]
                result = rl.resolve_apm_candidate(selection, project="demo", environment="dev",
                                                  gitops="eks_argocd_capability")
                self.assertEqual((result["datadog_agent_required"], result["datadog_siem_selected"]),
                                 (agent, datadog_siem))
                self.assertEqual((result["status"], result["activation"]), ("SOURCE_CANDIDATE_ONLY", "NOT_ACTIVATED"))
        with self.subTest(id="PY-X07"):
            for logs in ("unselected", "elastic_stack"):
                for siem in ("unselected", "elastic_security"):
                    for ai in ("unselected", "elasticsearch"):
                        changes = {"or": {"log_analytics": logs, "siem": siem, "ai_search": ai}}
                        result = self.project(changes)
                        self.assertEqual(result, expected_projection(reference(changes=changes)))
                        self.assertEqual(result["reference"]["selection"]["or"], dict(OR, **changes["or"]))
        with self.subTest(id="PY-X08"):
            for changes, route in (({"apm": "splunk_observability_cloud"}, "splunk_agent_otlp_http"),
                                   ({"log_analytics": "splunk"}, "aws_application_signals"),
                                   ({"siem": "splunk_enterprise_security"}, "aws_application_signals")):
                selection = reference(changes={"or": changes, "and": {"kustomize": True}})["selection"]
                self.assertEqual(rl.resolve_apm_candidate(selection, project="demo", environment="dev",
                                                          gitops="eks_argocd_capability")["trace_route"], route)
        with self.subTest(id="PY-X09"):
            for value in ("amazon_msk", "self_managed_kafka"):
                self.assertEqual(self.project({"or": {"event_streaming": value}})["blockers"], sorted(BASE_BLOCKERS))
            self.assertCode("INVALID_SELECTION", validate, reference(changes={"or": {"event_streaming": "unselected"}}),
                            expected_scope=make_scope())
            kafka = reference(changes={"or": {"event_streaming": "self_managed_kafka"}})
            projected = rl.project_application("data-workloads", reference=kafka, expected_scope=make_scope())
            self.assertEqual(projected["streaming"], {"status": "BLOCKED_CONTEXT"})
            self.assertIn("STREAMING_ROUTE_REQUIRED", projected["blockers"])
            self.assertEqual((projected["status"], projected["activation_permitted"]), ("BLOCKED", False))
        with self.subTest(id="PY-X10"):
            for changes in ({"log_analytics": "amazon_opensearch", "ai_search": "amazon_opensearch_service"},
                            {"log_analytics": "amazon_opensearch", "ai_search": "elasticsearch"}):
                self.assertEqual(self.project({"or": changes}), expected_projection(reference(changes={"or": changes})))
            for changes in ({"log_analytics": "amazon_opensearch_service"}, {"ai_search": "amazon_opensearch"}):
                self.assertCode("INVALID_SELECTION", validate, reference(changes={"or": changes}),
                                expected_scope=make_scope())
            switch = reference()
            switch["selection"]["or"]["a4_switch"] = "on"
            self.assertCode("INVALID_SELECTION", validate, switch, expected_scope=make_scope())
        with self.subTest(id="PY-X11"):
            appd = {"or": {"apm": "splunk_appdynamics"}, "and": {"kustomize": True}}
            selection = reference(changes=appd)["selection"]
            utc = timezone.utc
            result = rl.resolve_apm_candidate(selection, project="demo", environment="dev",
                                              gitops="eks_argocd_capability", appdynamics_route="otis_direct",
                                              as_of_utc=datetime(2027, 3, 31, 23, 59, 59, tzinfo=utc))
            self.assertEqual(result["candidate_paths"],
                             ["kubernetes/gitops/alternatives/apm/appdynamics-otis-export.template.yaml",
                              "kubernetes/addons/adot/m2a-selection.json"])
            self.assertEqual((result["trace_route"], result["appdynamics_sizing"]),
                             ("otis_direct", {"sampling_percentage": 100, "collector_replicas": 2, "queue_size": 2000}))
            for stamp in (datetime(2027, 4, 1, tzinfo=utc), datetime(2027, 4, 2, tzinfo=utc), datetime(2027, 3, 1)):
                self.assertCode("apm_otis_cutoff", rl.resolve_apm_candidate, selection, project="demo",
                                environment="dev", gitops="eks_argocd_capability", appdynamics_route="otis_direct",
                                as_of_utc=stamp)
            self.assertCode("apm_appdynamics_route", rl.resolve_apm_candidate, reference("stg", appd)["selection"],
                            project="demo", environment="stg", gitops="eks_argocd_capability",
                            appdynamics_route="otis_direct", as_of_utc=datetime(2027, 1, 1, tzinfo=utc))
            gateway = rl.resolve_apm_candidate(selection, project="demo", environment="dev",
                                               gitops="eks_argocd_capability", appdynamics_route="otig_gateway")
            self.assertEqual(gateway["candidate_paths"][0],
                             "kubernetes/gitops/alternatives/apm/appdynamics-otig-export.template.yaml")
            self.assertEqual(gateway["status"], "SOURCE_CANDIDATE_ONLY")
            no_adot = copy.deepcopy(appd)
            no_adot["and"]["opentelemetry_adot"] = False
            self.assertCode("ADOT_REQUIRED", validate, reference(changes=no_adot), expected_scope=make_scope())
        with self.subTest(id="PY-X12"):
            for pagerduty in (False, True):
                for helix in (False, True):
                    changes = {"and": {"pagerduty": pagerduty}, "optional": {"bmc_helix": helix}}
                    result = self.project(changes)
                    self.assertEqual((result["pagerduty"], result["capabilities"]["pagerduty"],
                                      result["optional"]["bmc_helix"]), (pagerduty, pagerduty, helix))
                    self.assertEqual(result, expected_projection(reference(changes=changes)))
        with self.subTest(id="PY-X13"):
            for siem in ("unselected", "sumo_logic_cloud_siem"):
                for solarwinds in (False, True):
                    changes = {"or": {"siem": siem}, "optional": {"solarwinds_observability": solarwinds}}
                    result = self.project(changes)
                    self.assertEqual(result, expected_projection(reference(changes=changes)))
                    self.assertFalse({"placement", "credentials", "secret"} & set(result))
        with self.subTest(id="PY-X14"):
            for group in ("or", "and"):
                ref = reference()
                ref["selection"][group]["network_firewall"] = True
                self.assertCode("INVALID_SELECTION", validate, ref, expected_scope=make_scope())
            for changes, required in (({}, False), ({"apm": "datadog"}, True), ({"siem": "sumo_logic_cloud_siem"}, True)):
                projected = rl.project_application("data-workloads", reference=reference(changes={"or": changes}),
                                                   expected_scope=make_scope())
                self.assertEqual("O23_ROUTE_CONTEXT_REQUIRED" in projected["blockers"], required)
        with self.subTest(id="PY-X15"):
            result = self.project({})
            self.assertEqual((result["optional"], result["capabilities"]), (OPT, AND))
            self.assertEqual(set(result), {"schema_version", "status", "activation_permitted", "reference", "registry",
                                           "gitops", "capabilities", "optional", "blockers", *AND})
            extra = reference()
            extra["selection"]["optional"]["vault_token"] = "x"
            self.assertCode("INVALID_SELECTION", validate, extra, expected_scope=make_scope())


# --------------------------------------------------------------------------- operation inputs

ARGO_K = {"and": {"kustomize": True}}
FLUX_K = {"or": {"gitops": "flux_cd"}, "and": {"kustomize": True}}


def image_inputs(ref, purpose="synthetic-app", deploy=False):
    host = JFROG_HOST if ref["selection"]["or"]["artifact_registry"] == "jfrog_artifactory" else None
    registry = "artifactory" if host else "ecr"
    data = {"registry": registry, "gitops": ref["selection"]["or"]["gitops"], "artifactory_host": host,
            "repository": app_repo(registry, purpose, ref["scope"]["environment"]), "build_commit": C, "build_tree": T1}
    if deploy:
        data["image_ref"] = data["repository"] + "@" + D1
    return data


def release_inputs(ref, purpose="synthetic-app", **changes):
    environment = ref["scope"]["environment"]
    data = {"registry": "ecr", "gitops": ref["selection"]["or"]["gitops"], "artifactory_host": None,
            "image_ref": app_repo("ecr", purpose, environment) + "@" + D1, "artifact_digest": D1,
            "lock_raw_sha256": "3" * 64, "lock_object_sha256": "4" * 64, "proposed_lock_object_sha256": None,
            "chain_sha256": "5" * 64, "rendered_inventory_sha256": None, "generated_inventory_sha256": None,
            "database": False, "settings_sha256": "6" * 64, "route_context_sha256": None,
            "route_contract_sha256": None, "build_source_commit": C if environment == "dev" else None,
            "signature_identity": IDENTITY if environment == "dev" else None}
    data.update(changes)
    return data


def argo_inputs(app="sample-api", **changes):
    sample = app == "sample-api"
    purpose = "synthetic-app" if sample else "dbt"
    data = {"registry": "ecr", "gitops": "eks_argocd_capability", "artifactory_host": None,
            "contract_sha256": "5" * 64, "inventory_sha256": "6" * 64, "boundary_sha256": "7" * 64,
            "image_ref": app_repo("ecr", purpose) + "@" + D1, "lock_raw_sha256": "3" * 64,
            "lock_object_sha256": "4" * 64, "revision": C,
            "source_path": "kubernetes/apps/{}/releases/rendered/dev{}".format(app, "/overlays/dev" if sample else ""),
            "repository_url": "https://git.example.invalid/demo", "cluster_url": ARN,
            "workload_namespace": "demo-app" if sample else "demo-data", "argo_namespace": "argocd",
            "application_name": "demo-" + app, "rendered_inventory_sha256": "8" * 64}
    data.update(changes)
    return data


def flux_inputs(**changes):
    data = {"project": "demo", "gitops": "flux_cd", "parameters_sha256": "5" * 64,
            "expected_ownership_sha256": "6" * 64, "contract_sha256": "7" * 64, "inventory_sha256": "8" * 64,
            "boundary_sha256": "9" * 64}
    data.update(changes)
    return data


def promotion_inputs(source="dev", target="stg", **changes):
    data = {"registry": "ecr", "gitops": "eks_argocd_capability", "artifactory_host": None,
            "source_scope": make_scope(source), "target_scope": make_scope(target),
            "source_ref": app_repo("ecr", "synthetic-app", source) + "@" + D1,
            "target_ref": app_repo("ecr", "synthetic-app", target) + "@" + D1,
            "artifact_digest": D1, "signature_identity": IDENTITY, "issuer": ISSUER, "plan_sha256": "9" * 64}
    data.update(changes)
    return data


def inspect(ref, operation, app, purpose, inputs, **kwargs):
    environment = kwargs.pop("environment", ref["scope"]["environment"])
    return sc.inspect_operation(ref, expected_scope=make_scope(environment), operation=operation, app=app,
                                purpose=purpose, operation_inputs=inputs, **kwargs)


def profile_obs(**extra):
    obs = {"context_bytes": b"{}", "context_digest": H(b"{}"), "envelopes": {"E104": b"{}"},
           "producer_snapshot_bytes": b"{}", "consumer_commit": C, "consumer_tree": T1,
           "operation_approval_ref": "APR-OP-1", "operation_evidence_refs": ["EV-OP-1"], "observed_inputs": {},
           "profile_bytes": canon({"schema_version": 1}), "profile_approval_ref": "APR-PROFILE-1",
           "profile_evidence_refs": ["EV-PROFILE-1"]}
    obs.update(extra)
    return obs


class OperationInputs(Guarded):
    def test_roles_and_selection(self):
        """REL-01."""
        ref = reference()
        with self.subTest(case_id="REL-01.no_inputs"):
            self.assertEqual(inspect(ref, "image-static", "sample-api", "synthetic-app", None), OBSERVATION_REQUIRED)
        with self.subTest(case_id="REL-01.no_observation"):
            self.assertEqual(inspect(ref, "image-static", "sample-api", "synthetic-app", image_inputs(ref)),
                             PROFILE_REQUIRED)
        for case, call in (
                ("scope_account", lambda: sc.inspect_operation(
                    ref, expected_scope=make_scope(account_id="111111111111"), operation="image-static",
                    app="sample-api", purpose="synthetic-app", operation_inputs=None)),
                ("unknown_enum", lambda: inspect(reference(changes={"or": {"apm": "unknown"}}), "image-static",
                                                 "sample-api", "synthetic-app", None)),
                ("other_purpose", lambda: inspect(ref, "image-static", "sample-api", "dbt", None)),
                ("unknown_app", lambda: inspect(ref, "image-static", "other-app", "synthetic-app", None)),
                ("trivy_off", lambda: inspect(reference(changes={"and": {"trivy": False}}), "image-static",
                                              "sample-api", "synthetic-app", None)),
                ("unknown_operation", lambda: inspect(ref, "image-push", "sample-api", "synthetic-app", None))):
            with self.subTest(case_id="REL-01." + case):
                self.assertCode(REFUSED, call)
        jfrog = reference(changes={"or": {"artifact_registry": "jfrog_artifactory"}, "and": {"kustomize": True}})
        for case, ref_, operation, app, purpose, edges in (
                ("ecr_static", ref, "image-static", "sample-api", "synthetic-app", ["E104"]),
                ("jfrog_render", jfrog, "release-render", "sample-api", "synthetic-app", ["E093", "E100", "E102", "E104"]),
                ("dbt_argo", ref, "argo-render", "data-workloads", "dbt", ["E095", "E102", "E104"]),
                ("flux_tenancy", reference(changes=FLUX_K), "flux-tenancy", None, None, ["E102"])):
            with self.subTest(case_id="REL-01.edges." + case):
                self.assertEqual(sc._roles(ref_, make_scope(), operation, app, purpose)[1], edges)

    def test_prebuild_has_no_future_evidence(self):
        """REL-04."""
        ref = reference()
        for operation in ("image-static", "image-build"):
            with self.subTest(case_id="REL-04." + operation):
                self.assertEqual(inspect(ref, operation, "sample-api", "synthetic-app", image_inputs(ref)),
                                 PROFILE_REQUIRED)
            for field in ("image_ref", "manifest_sha256", "attestation_sha256", "dependency_bundle_sha256"):
                with self.subTest(case_id="REL-04.{}.inject_{}".format(operation, field)):
                    inputs = image_inputs(ref)
                    inputs[field] = app_repo("ecr", "synthetic-app") + "@" + D1 if field == "image_ref" else "e" * 64
                    self.assertCode(REFUSED, inspect, ref, operation, "sample-api", "synthetic-app", inputs)
        for case, change in (("build_commit_main", {"build_commit": "main"}),
                             ("repository_other_purpose", {"repository": app_repo("ecr", "dbt")})):
            with self.subTest(case_id="REL-04." + case):
                inputs = dict(image_inputs(ref), **change)
                self.assertCode(REFUSED, inspect, ref, "image-build", "sample-api", "synthetic-app", inputs)
        with self.subTest(case_id="REL-04.stg_build"):
            stg = reference("stg")
            self.assertCode(REFUSED, inspect, stg, "image-build", "sample-api", "synthetic-app", image_inputs(stg))
        with self.subTest(case_id="REL-04.deploy_needs_image_ref"):
            self.assertEqual(inspect(ref, "image-deploy", "sample-api", "synthetic-app", image_inputs(ref, deploy=True)),
                             PROFILE_REQUIRED)
            self.assertCode(REFUSED, inspect, ref, "image-deploy", "sample-api", "synthetic-app", image_inputs(ref))
        with self.subTest(case_id="REL-04.no_post_build_bundle"):
            with mock.patch.object(sc, "_validate_inputs", wraps=sc._validate_inputs) as validated:
                self.assertCode(REFUSED, inspect, ref, "image-build", "sample-api", "synthetic-app", image_inputs(ref),
                                observation={"dependency_bundle": {}})
                validated.assert_not_called()
            with mock.patch.object(sc, "_validate_inputs", wraps=sc._validate_inputs) as validated:
                self.assertCode(REFUSED, inspect, ref, "image-deploy", "sample-api", "synthetic-app",
                                image_inputs(ref, deploy=True), observation={"dependency_bundle": {}})
                self.assertEqual(validated.call_count, 1)

    def test_routes_and_render_inputs(self):
        """REL-05 (public schema per route; the render gates of release_lock are in test_release_lock)."""
        argo = reference(changes=ARGO_K)
        flux = reference(changes=FLUX_K)
        positives = (
            ("render", argo, "release-render", "sample-api", "synthetic-app", release_inputs(argo)),
            ("record", argo, "release-record", "sample-api", "synthetic-app",
             release_inputs(argo, proposed_lock_object_sha256="7" * 64)),
            ("rollback_no_settings", argo, "release-rollback", "sample-api", "synthetic-app",
             release_inputs(argo, proposed_lock_object_sha256="7" * 64, settings_sha256=None)),
            ("apm", argo, "apm-render", "sample-api", "synthetic-app",
             release_inputs(argo, route_context_sha256="8" * 64)),
            ("generate", flux, "release-generate", "sample-api", "synthetic-app",
             release_inputs(flux, rendered_inventory_sha256="8" * 64, generated_inventory_sha256="9" * 64)),
            ("dbt_render", argo, "release-render", "data-workloads", "dbt", release_inputs(argo, "dbt")),
            ("stg_render", reference("stg", ARGO_K), "release-render", "sample-api", "synthetic-app",
             release_inputs(reference("stg", ARGO_K))),
            ("argo", argo, "argo-render", "sample-api", "synthetic-app", argo_inputs()),
            ("argo_dbt", reference(), "argo-render", "data-workloads", "dbt", argo_inputs("data-workloads")),
            ("flux_tenancy", flux, "flux-tenancy", None, None, flux_inputs()),
            ("promotion_source", reference(), "promotion-source", "sample-api", "synthetic-app", promotion_inputs()),
            ("promotion_target", reference("stg"), "promotion-target", "sample-api", "synthetic-app",
             promotion_inputs()),
        )
        for case, ref, operation, app, purpose, inputs in positives:
            with self.subTest(case_id="REL-05.positive." + case):
                self.assertEqual(inspect(ref, operation, app, purpose, inputs), PROFILE_REQUIRED)
        negatives = (
            ("render_proposed", argo, "release-render", "sample-api", "synthetic-app",
             release_inputs(argo, proposed_lock_object_sha256="7" * 64)),
            ("record_without_proposal", argo, "release-record", "sample-api", "synthetic-app", release_inputs(argo)),
            ("render_settings_null", argo, "release-render", "sample-api", "synthetic-app",
             release_inputs(argo, settings_sha256=None)),
            ("apm_route_null", argo, "apm-render", "sample-api", "synthetic-app", release_inputs(argo)),
            ("apm_dbt", argo, "apm-render", "data-workloads", "dbt",
             release_inputs(argo, "dbt", route_context_sha256="8" * 64)),
            ("generated_without_flux", argo, "release-render", "sample-api", "synthetic-app",
             release_inputs(argo, rendered_inventory_sha256="8" * 64, generated_inventory_sha256="9" * 64)),
            ("flux_generated_missing", flux, "release-generate", "sample-api", "synthetic-app",
             release_inputs(flux, rendered_inventory_sha256="8" * 64)),
            ("dbt_database", argo, "release-render", "data-workloads", "dbt", release_inputs(argo, "dbt", database=True)),
            ("digest_mismatch", argo, "release-render", "sample-api", "synthetic-app",
             release_inputs(argo, artifact_digest="sha256:" + "2" * 64)),
            ("dev_source_missing", argo, "release-render", "sample-api", "synthetic-app",
             release_inputs(argo, build_source_commit=None)),
            ("identity_wildcard", argo, "release-render", "sample-api", "synthetic-app",
             release_inputs(argo, signature_identity=IDENTITY.replace("refs/heads/main", "*"))),
            ("prefixed_hash", argo, "release-render", "sample-api", "synthetic-app",
             release_inputs(argo, lock_raw_sha256="sha256:" + "3" * 64)),
            ("extra_field", argo, "release-render", "sample-api", "synthetic-app", release_inputs(argo, app="x")),
            ("stg_source", reference("stg", ARGO_K), "release-render", "sample-api", "synthetic-app",
             release_inputs(reference("stg", ARGO_K), build_source_commit=C)),
            ("render_flux_on_argo", argo, "release-generate", "sample-api", "synthetic-app",
             release_inputs(argo, rendered_inventory_sha256="8" * 64, generated_inventory_sha256="9" * 64)),
            ("argo_revision_zero", argo, "argo-render", "sample-api", "synthetic-app", argo_inputs(revision="0" * 40)),
            ("argo_foreign_cluster", argo, "argo-render", "sample-api", "synthetic-app",
             argo_inputs(cluster_url=ARN.replace("999999999999", "888888888888"))),
            ("argo_namespace", argo, "argo-render", "sample-api", "synthetic-app", argo_inputs(argo_namespace="argo")),
            ("argo_workload_namespace", argo, "argo-render", "sample-api", "synthetic-app",
             argo_inputs(workload_namespace="demo-data")),
            ("argo_source_path", argo, "argo-render", "sample-api", "synthetic-app",
             argo_inputs(source_path="kubernetes/apps/sample-api/releases/rendered/stg/overlays/stg")),
            ("argo_http_repository", argo, "argo-render", "sample-api", "synthetic-app",
             argo_inputs(repository_url="http://git.example.invalid/demo")),
            ("argo_application_name", argo, "argo-render", "sample-api", "synthetic-app",
             argo_inputs(application_name="Demo_App")),
            ("argo_on_flux", flux, "argo-render", "sample-api", "synthetic-app", argo_inputs(gitops="flux_cd")),
            ("argo_sample_without_kustomize", reference(), "argo-render", "sample-api", "synthetic-app", argo_inputs()),
            ("flux_mixed_field", flux, "flux-tenancy", None, None, flux_inputs(image_ref="x")),
            ("flux_project", flux, "flux-tenancy", None, None, flux_inputs(project="other")),
            ("flux_with_app", flux, "flux-tenancy", "sample-api", "synthetic-app", flux_inputs()),
            ("promotion_issuer", reference(), "promotion-source", "sample-api", "synthetic-app",
             promotion_inputs(issuer="https://issuer.example.invalid")),
            ("promotion_target_account", reference(), "promotion-source", "sample-api", "synthetic-app",
             promotion_inputs(target_ref=app_repo("ecr", "synthetic-app", "stg").replace("888888888888", "111111111111")
                              + "@" + D1)),
            ("promotion_skip", reference(), "promotion-source", "sample-api", "synthetic-app",
             promotion_inputs("dev", "prod")),
            ("promotion_plan_prefix", reference(), "promotion-source", "sample-api", "synthetic-app",
             promotion_inputs(plan_sha256="sha256:" + "9" * 64)),
            ("promotion_role_scope", reference(), "promotion-target", "sample-api", "synthetic-app", promotion_inputs()),
        )
        for case, ref, operation, app, purpose, inputs in negatives:
            with self.subTest(case_id="REL-05.refused." + case):
                self.assertCode(REFUSED, inspect, ref, operation, app, purpose, inputs)

    def test_inactive_and_route(self):
        """REL-09 (selection side; settings and component rules are in test_release_lock)."""
        for apm, legacy, o23 in (("cloudwatch_application_signals", False, False), ("datadog", False, True),
                                 ("dynatrace", True, True)):
            with self.subTest(case_id="REL-09." + apm):
                result = rl.project_application("sample-api", reference=reference(changes={"or": {"apm": apm},
                                                                                            "and": {"kustomize": True}}),
                                                expected_scope=make_scope())
                self.assertEqual((result["status"], result["activation_permitted"]), ("BLOCKED", False))
                self.assertEqual(result["apm"]["status"], "SOURCE_CANDIDATE_ONLY")
                self.assertEqual(("LEGACY_PROFILE_UNSUPPORTED" in result["blockers"],
                                  "O23_ROUTE_CONTEXT_REQUIRED" in result["blockers"]), (legacy, o23))
                self.assertIn("SETTINGS_REQUIRED", result["blockers"])
        with self.subTest(case_id="REL-09.kustomize_off"):
            result = rl.project_application("sample-api", reference=reference(), expected_scope=make_scope())
            self.assertTrue({"KUSTOMIZE_REQUIRED", "O05_PENDING"} <= set(result["blockers"]))
            self.assertIs(result["activation_permitted"], False)


# --------------------------------------------------------------------------- operation evidence

def artifact_fixture(media="oci-manifest", registry="ecr"):
    """Independent artifact observation for _artifact_security (REL-07). Returns a dict of call arguments."""
    manifests = {
        "oci-manifest": {"schemaVersion": 2, "mediaType": "application/vnd.oci.image.manifest.v1+json",
                         "config": {"mediaType": "application/vnd.oci.image.config.v1+json",
                                    "digest": "sha256:" + "3" * 64, "size": 12}, "layers": []},
        "docker-manifest": {"schemaVersion": 2, "mediaType": "application/vnd.docker.distribution.manifest.v2+json",
                            "config": {"mediaType": "application/vnd.docker.container.image.v1+json",
                                       "digest": "sha256:" + "3" * 64, "size": 12}, "layers": []},
        "oci-index": {"schemaVersion": 2, "mediaType": "application/vnd.oci.image.index.v1+json",
                      "manifests": [{"mediaType": "application/vnd.oci.image.manifest.v1+json", "size": 132,
                                     "digest": "sha256:" + "4" * 64}]},
        "docker-list": {"schemaVersion": 2, "mediaType": "application/vnd.docker.distribution.manifest.list.v2+json",
                        "manifests": [{"mediaType": "application/vnd.docker.distribution.manifest.v2+json",
                                       "size": 132, "digest": "sha256:" + "4" * 64}]},
    }
    manifest = manifests[media]
    manifest_sha = HC(manifest)
    artifact = "sha256:" + manifest_sha
    repository = app_repo(registry, "synthetic-app")
    image = repository + "@" + artifact
    root = "registry" if registry == "ecr" else "artifactory"
    state = {"backend_kind": "LOCAL", "scope": make_scope(), "state_key": root + "/dev"}
    snapshot = {"repository_url": repository} if registry == "ecr" else {"local": "demo-dev-docker-local"}
    generation = {"root": root, "source_commit": PC, "source_tree": PT, "state_identity": state,
                  "output_selector": ("artifact_reference_candidate.application_repositories.synthetic-app"
                                      if registry == "ecr" else "artifactory_repositories_candidate.candidate.local"),
                  "snapshot_raw_sha256": "5" * 64}
    receipts = {"signature": "6" * 64, "cyclonedx": "7" * 64, "vuln": "8" * 64}
    documents = {manifest_sha: manifest, "5" * 64: snapshot}
    for predicate, key in receipts.items():
        documents[key] = {"artifact_digest": artifact, "repository": repository, "predicate_type": predicate,
                          "issuer": ISSUER, "certificate_identity": IDENTITY}
    edge = {"status": "READY_OFFLINE", "producer": {"root": root}, "source_commit": PC, "source_tree": PT,
            "state_identity": state}
    bundle = {"edges": {"E056" if registry == "ecr" else "E135": edge},
              "comparisons": {} if registry == "ecr" else {"E135": {"repository": repository}}}
    media_type = manifest["mediaType"]
    doc = {"schema_version": 1, "kind": "application-artifact-observation-v1", "scope": make_scope(),
           "app": "sample-api", "purpose": "synthetic-app", "lane": "amazon_ecr" if registry == "ecr" else "jfrog_artifactory",
           "operation": "image-deploy", "consumer_commit": C, "consumer_tree": T1,
           "selection_payload_sha256": "9" * 64, "profile_binding_sha256": "a" * 64, "bundle_sha256": "b" * 64,
           "security_observation_sha256": "c" * 64, "repository": repository, "repository_generation": generation,
           "image_ref": image, "artifact_digest": artifact,
           "manifest_document": {"repository": repository, "image_ref": image, "manifest_digest": artifact,
                                 "media_type": media_type, "manifest_raw_sha256": manifest_sha},
           "source_provenance_document": {"repository_full_name": "owner/repo", "build_commit": C, "build_tree": T1,
                                          "artifact_digest": artifact, "build_identity_sha256": "d" * 64,
                                          "source_receipt_sha256": "e" * 64},
           "signature_document": {"artifact_digest": artifact, "issuer": ISSUER, "certificate_identity": IDENTITY,
                                  "verification_receipt_sha256": receipts["signature"],
                                  "verified_at": "2026-12-01T12:07:00Z"},
           "attestation_documents": {p: {"artifact_digest": artifact, "predicate_type": p,
                                         "verification_receipt_sha256": receipts[p]} for p in ("cyclonedx", "vuln")},
           "artifact_owner_document": {"repository": repository, "artifact_digest": artifact,
                                       "owner_review_sha256": "f" * 64},
           "checked_at": "2026-12-01T12:05:00Z", "valid_until": "2026-12-01T12:20:00Z"}
    context = {"reviewed_commits": [PC, C], "reviewed_commit_trees": {PC: PT, C: T1}, "state_registry": {root: state}}
    inputs = {"image_ref": image, "build_commit": C, "build_tree": T1}
    return dict(doc=doc, context=context, inputs=inputs, now=T, bundle=bundle,
                security={"security_observation_sha256": "c" * 64}, documents=documents, repository=repository)


def build_fixture(registry="ecr"):
    """Independent pre-build registry/runner/role readbacks for _build_security (REL-11)."""
    repo_url = app_repo(registry, "synthetic-app")
    root = "registry" if registry == "ecr" else "artifactory"
    state = {"backend_kind": "LOCAL", "scope": make_scope(), "state_key": root + "/dev"}
    generation = {"root": root, "source_commit": PC, "source_tree": PT, "state_identity": state,
                  "repository_output_selector": ("artifact_reference_candidate.application_repositories.synthetic-app"
                                                 if registry == "ecr" else
                                                 "artifactory_repositories_candidate.candidate.local"),
                  "builder_output_selector": "delivery" if registry == "ecr" else "artifactory_oidc_candidate.candidate",
                  "repository_snapshot_sha256": "1" * 64, "builder_snapshot_sha256": "2" * 64}
    runner = {"repository_full_name": "owner/repo", "repository_id": "18", "environment": "image-publish",
              "ref": "refs/heads/main", "workflow_ref": "owner/repo/.github/workflows/image-supply-chain.yml@refs/heads/main",
              "workflow_sha256": "3" * 64, "environment_protection_sha256": "4" * 64, "checkout_commit": C,
              "checkout_tree": T1, "transport_readback_sha256": "5" * 64}
    review = {"owner_identity_sha256": "6" * 64, "review_sha256": "7" * 64,
              "checked_at": "2026-12-01T12:05:00Z", "valid_until": "2026-12-01T12:20:00Z"}
    documents = {}
    if registry == "ecr":
        arn = "arn:aws:ecr:ca-central-1:999999999999:repository/demo-dev-ecr-synthetic-app"
        locked = "arn:aws:ecr:ca-central-1:999999999999:repository/demo-dev-ecr-mirror-istio"
        repos = {"synthetic-app": {"repository_arn": arn, "repository_url": repo_url}}
        provider = "arn:aws:iam::999999999999:oidc-provider/token.actions.githubusercontent.com"
        role = "arn:aws:iam::999999999999:role/demo-dev-role-github-publish"
        documents["1" * 64] = {"scope": make_scope(), "application_repositories": copy.deepcopy(repos),
                               "locked_repositories": {"istio": {"repository_arn": locked}}}
        documents["2" * 64] = {"app_release_purposes": ["synthetic-app"], "github_publish_role_arn": role,
                               "github_oidc_provider_arn": provider}
        documents["8" * 64] = {"Version": "2012-10-17", "Statement": [{
            "Sid": "GitHubActionsExactSubjects", "Effect": "Allow", "Principal": {"Federated": provider},
            "Action": "sts:AssumeRoleWithWebIdentity", "Condition": {"StringEquals": {
                "token.actions.githubusercontent.com:aud": "sts.amazonaws.com",
                "token.actions.githubusercontent.com:sub": ["repo:owner/repo:environment:image-publish"]}}}]}
        documents["9" * 64] = {"Version": "2012-10-17", "Statement": [
            {"Sid": "RegistryLogin", "Effect": "Allow", "Action": ["ecr:GetAuthorizationToken"], "Resource": ["*"]},
            {"Sid": "PushToListedRepositories", "Effect": "Allow",
             "Action": ["ecr:BatchCheckLayerAvailability", "ecr:InitiateLayerUpload", "ecr:UploadLayerPart",
                        "ecr:CompleteLayerUpload", "ecr:PutImage", "ecr:BatchGetImage", "ecr:DescribeImages",
                        "ecr:GetDownloadUrlForLayer"], "Resource": [arn]},
            {"Sid": "StartThisDeployProjectOnly", "Effect": "Allow", "Action": ["codebuild:BatchGetBuilds"],
             "Resource": ["arn:aws:codebuild:ca-central-1:999999999999:project/demo-dev-codebuild-deploy"]},
            {"Sid": "ReadThisDeployLogs", "Effect": "Allow", "Action": ["logs:GetLogEvents", "logs:FilterLogEvents"],
             "Resource": ["arn:aws:logs:ca-central-1:999999999999:log-group:/aws/codebuild/demo-dev-codebuild-deploy:*"]}]}
        documents["a" * 64] = []
        readback = {"repository_arn": arn, "repository_url": repo_url, "repository_name": "demo-dev-ecr-synthetic-app",
                    "registry_id": "999999999999", "selected_application_repositories": repos,
                    "locked_repository_arns": [locked], "repository_policy_sha256": "b" * 64,
                    "encryption_readback_sha256": "c" * 64, "tag_mutability_readback_sha256": "d" * 64}
        builder = {"role_arn": role, "role_id": "AROA" + "A1B2C3D4E5F6G7H8J", "provider_arn": provider,
                   "provider_url": "https://token.actions.githubusercontent.com", "client_ids": ["sts.amazonaws.com"],
                   "max_session_duration": 3600, "trust_policy_sha256": "8" * 64, "inline_policy_sha256": "9" * 64,
                   "attached_policies_sha256": "a" * 64, "permissions_boundary_sha256": "e" * 64,
                   "session_restrictions_sha256": "f" * 64, "effective_permissions_sha256": "0" * 63 + "1"}
    else:
        documents["1" * 64] = {"local": "demo-dev-docker-local"}
        documents["2" * 64] = {"github": {"provider_name": "demo-dev-github", "audience": "jfrog-demo-dev"},
                               "identity_mappings": {"publish": "demo-dev-publish"},
                               "groups": {"publish": "demo-dev-ci-publish"}}
        readback = {"host": JFROG_HOST, "local_key": "demo-dev-docker-local", "mirror_key": "demo-dev-docker-remote",
                    "application_repository": repo_url, "repository_config_sha256": "b" * 64,
                    "repository_permissions_sha256": "c" * 64}
        builder = {"provider_name": "demo-dev-github", "issuer_url": "https://token.actions.githubusercontent.com",
                   "provider_type": "GitHub", "organization": "owner", "audience": "jfrog-demo-dev",
                   "permissive_configuration": False, "mapping_name": "demo-dev-publish",
                   "claims": {"sub": "repo:owner/repo:environment:image-publish",
                              "workflow_ref": "owner/repo/.github/workflows/image-supply-chain.yml@refs/heads/main"},
                   "group_name": "demo-dev-ci-publish", "group_auto_join": False, "group_admin_privileges": False,
                   "permission_targets": {"demo-dev-docker-local": {"include": ["**"],
                                                                    "actions": ["READ", "WRITE", "ANNOTATE"]}},
                   "token_audience": "jfrt@*", "token_lifetime_seconds": 900,
                   "provider_readback_sha256": "d" * 64, "mapping_readback_sha256": "e" * 64,
                   "group_readback_sha256": "f" * 64, "permission_readback_sha256": "0" * 63 + "1",
                   "effective_permissions_sha256": "0" * 63 + "2"}
    doc = {"schema_version": 1, "kind": "registry-build-observation-v1", "scope": make_scope(), "app": "sample-api",
           "purpose": "synthetic-app", "lane": "amazon_ecr" if registry == "ecr" else "jfrog_artifactory",
           "repository": repo_url, "consumer_commit": C, "consumer_tree": T1, "selection_payload_sha256": "9" * 64,
           "profile_binding_sha256": "a" * 64, "producer": generation, "repository_readback": readback,
           "builder_readback": builder, "runner_readback": runner, "approval_binding": review}
    context = {"reviewed_commits": [PC, C], "reviewed_commit_trees": {PC: PT, C: T1}, "state_registry": {root: state}}
    inputs = {"repository": repo_url, "build_commit": C, "build_tree": T1,
              "artifactory_host": JFROG_HOST if registry != "ecr" else None}
    return dict(doc=doc, context=context, inputs=inputs, now=T, documents=documents)


class OperationEvidence(Guarded):
    def test_exact_versions_and_independent_refs(self):
        """REL-02 lower layers: profile shapes, role-specific require results and the comparison gate."""
        base = profile_obs()
        extras = ((), ("dependency_bundle",), ("build_security_observation",),
                  ("dependency_bundle", "bootstrap_security_observation"),
                  ("dependency_bundle", "security_observation", "artifact_observation"))
        for extra in extras:
            with self.subTest(case_id="REL-02.shape." + "+".join(extra or ("profile",))):
                obs = dict(base, **{key: {} for key in extra})
                self.assertEqual(sc._profile_refs(obs), {"APR-PROFILE-1", "EV-PROFILE-1"})
        for case, change in (("partial_security", {"security_observation": {}}),
                             ("security_without_artifact", {"dependency_bundle": {}, "security_observation": {}}),
                             ("caller_status", {"status": "SELECTION_BOUND_OFFLINE"}),
                             ("shared_profile_ref", {"profile_evidence_refs": ["APR-PROFILE-1"]}),
                             ("no_profile_evidence", {"profile_evidence_refs": []}),
                             ("schema_two_without_inventory", {"profile_bytes": canon({"schema_version": 2})}),
                             ("schema_three", {"profile_bytes": canon({"schema_version": 3})})):
            with self.subTest(case_id="REL-02.shape_refused." + case):
                self.assertCode("INVALID_SELECTION", sc._profile_refs, dict(base, **change))
        with self.subTest(case_id="REL-02.schema_two_inventory"):
            obs = dict(base, profile_bytes=canon({"schema_version": 2}), notification_inventory_bytes=b"{}",
                       notification_inventory_raw_sha256=H(b"{}"))
            self.assertEqual(sc._profile_refs(obs), {"APR-PROFILE-1", "EV-PROFILE-1"})
        argo, flux, ref = reference(changes=ARGO_K), reference(changes=FLUX_K), reference()
        for case, ref_, operation, app, purpose, inputs in (
                ("release_render", argo, "release-render", "sample-api", "synthetic-app", release_inputs(argo)),
                ("argo_render", argo, "argo-render", "sample-api", "synthetic-app", argo_inputs()),
                ("image_build", ref, "image-build", "sample-api", "synthetic-app", image_inputs(ref)),
                ("image_deploy", ref, "image-deploy", "sample-api", "synthetic-app", image_inputs(ref, deploy=True)),
                ("flux_tenancy", flux, "flux-tenancy", None, None, flux_inputs()),
                ("promotion_source", ref, "promotion-source", "sample-api", "synthetic-app", promotion_inputs())):
            with self.subTest(case_id="REL-02.current_required." + case):
                self.assertCode("CURRENT_SECURITY_OBSERVATION_REQUIRED", sc.require_trusted_selection, ref_,
                                expected_scope=make_scope(), operation=operation, app=app, purpose=purpose,
                                operation_inputs=inputs)
        with self.subTest(case_id="REL-02.static_pending"):
            self.assertCode("B10_TRUSTED_SELECTION_PENDING", sc.require_trusted_selection, ref,
                            expected_scope=make_scope(), operation="image-static", app="sample-api",
                            purpose="synthetic-app", operation_inputs=image_inputs(ref))
            self.assertCode("B10_TRUSTED_SELECTION_PENDING", sc.require_trusted_selection, ref,
                            expected_scope=make_scope())
        with self.subTest(case_id="REL-02.comparison_gate"):
            with mock.patch.object(sc, "_compare", wraps=sc._compare) as compare:
                nine = {key: base[key] for key in sc._OBSERVATION_FIELDS}
                self.assertEqual(inspect(ref, "image-static", "sample-api", "synthetic-app", image_inputs(ref),
                                         observation=nine, now=T), PROFILE_REQUIRED)
                self.assertEqual(inspect(ref, "image-static", "sample-api", "synthetic-app", image_inputs(ref),
                                         observation=base), PROFILE_REQUIRED)
                compare.assert_not_called()
                # DEV reaches the comparison; these synthetic bytes are not an anchored context, so it refuses.
                self.assertCode(REFUSED, inspect, ref, "image-static", "sample-api", "synthetic-app",
                                image_inputs(ref), observation=base, now=T)
                self.assertEqual(compare.call_count, 1)
                # REL-07 split: an STG role never compares, even with a full profile shape and a clock.
                self.assertEqual(inspect(reference("stg"), "promotion-target", "sample-api", "synthetic-app",
                                         promotion_inputs(), observation=base, now=T), PROFILE_REQUIRED)
                self.assertEqual(compare.call_count, 1)

    def test_every_hash_of_a_readback_names_a_document(self):
        """REL-02: null is accepted for the permissions boundary only."""
        binder, role = sc._binder(), build_fixture()["doc"]["builder_readback"]
        hashes = {name: value for name, value in role.items() if name.endswith("_sha256")}
        self.assertEqual(len(hashes), 6)
        anchored = {"d" + str(n) + "0" * 62: b"" for n in range(len(hashes))}
        role = dict(role, **dict(zip(hashes, anchored)))
        sc._require_documents(binder, [{"nested": role}], anchored)
        sc._require_documents(binder, dict(role, permissions_boundary_sha256=None), anchored)
        for name in hashes:
            with self.subTest(case_id="REL-02.document." + name):
                with self.assertRaises(ValueError):
                    sc._require_documents(binder, dict(role, **{name: "ab" * 32}), anchored)
                if name != "permissions_boundary_sha256":
                    with self.assertRaises(ValueError):
                        sc._require_documents(binder, dict(role, **{name: None}), anchored)

    def test_selected_phase_closure(self):
        """REL-03: the requested root phases must equal the independently listed closure before binding."""
        binder = sc._binder()
        selected = ["technology-selection:resolved", "platform:cluster", "platform-addons:prerequisites",
                    "platform-addons:jfrog-app-bound", "platform-addons:vault-bound", "platform-addons:workloads",
                    "platform-addons:argo-ready", "platform-addons:protected-bootstrap", "database:resource",
                    "database:compute-bound", "observability:log-failure-bound",
                    "observability:splunk-destination-bound", "observability:pagerduty-destination-bound",
                    "observability:egress-bound", "observability:selection-bound"]
        full = reference(changes={"or": {"artifact_registry": "jfrog_artifactory",
                                         "secrets_management": "hashicorp_vault", "log_analytics": "splunk"},
                                  "and": {"kustomize": True, "pagerduty": True}})
        sample_expected = {
            "platform-addons": ["platform-addons:prerequisites", "platform-addons:jfrog-app-bound",
                                "platform-addons:vault-bound", "platform-addons:workloads", "platform-addons:argo-ready"],
            "database": ["database:resource", "database:compute-bound"],
            "observability": ["observability:log-failure-bound", "observability:splunk-destination-bound",
                              "observability:pagerduty-destination-bound", "observability:egress-bound"]}
        dbt_expected = {"platform-addons": ["platform-addons:prerequisites", "platform-addons:jfrog-app-bound",
                                            "platform-addons:vault-bound", "platform-addons:workloads",
                                            "platform-addons:argo-ready"]}
        flux_expected = {"platform-addons": ["platform-addons:prerequisites"]}

        def run(root_phases, operation="release-render", app="sample-api", purpose="synthetic-app", ref=full,
                database=True, phases=selected):
            raw = {"context_bytes": b"{}", "context_digest": H(b"{}"), "consumer_commit": C, "consumer_tree": T1}
            obs = dict(raw, dependency_bundle={"root_phases": root_phases, "observation": raw})
            with mock.patch.object(binder, "bind_handoff_bundle", wraps=binder.bind_handoff_bundle) as bind:
                # The synthetic observation is not a bound bundle: the real binder blocks it afterwards.
                self.assertCode("INVALID_SELECTION", sc._operation_bundle, binder, obs, make_scope(), ref,
                                {"selected_phases": list(phases)}, operation, app, purpose, {"database": database},
                                T, set())
            return bind, raw

        for case, expected, kwargs in (("sample", sample_expected, {}),
                                       ("dbt", dbt_expected, dict(app="data-workloads", purpose="dbt", database=False)),
                                       ("flux_tenancy", flux_expected, dict(operation="flux-tenancy", app=None,
                                                                            purpose=None, database=False))):
            with self.subTest(case_id="REL-03.closure." + case):
                bind, raw = run(copy.deepcopy(expected), **kwargs)
                bind.assert_called_once_with(expected_scope=make_scope(), root_phases=expected, observation=raw, now=T)
        moved = copy.deepcopy(sample_expected)
        moved["platform-addons"][1:3] = moved["platform-addons"][2:0:-1]
        variants = {
            "extra_phase": dict(sample_expected, observability=sample_expected["observability"]
                                + ["observability:selection-bound"]),
            "missing_phase": dict(sample_expected, observability=sample_expected["observability"][:-1]),
            "same_root_order": moved,
        }
        for case, root_phases in variants.items():
            with self.subTest(case_id="REL-03.refused." + case):
                bind, _ = run(root_phases)
                bind.assert_not_called()
        with self.subTest(case_id="REL-03.refused.inactive_phase"):
            bind, _ = run(copy.deepcopy(sample_expected),
                          phases=[p for p in selected if p != "platform-addons:vault-bound"])
            bind.assert_not_called()
        with self.subTest(case_id="REL-03.refused.prebuild"):
            bind, _ = run(copy.deepcopy(flux_expected), operation="image-build", database=False)
            bind.assert_not_called()

    def test_artifact_receipts(self):
        """REL-07 (N05 part): receipt and manifest comparison on independent documents."""
        binder = sc._binder()
        for media, registry in (("oci-manifest", "ecr"), ("docker-manifest", "ecr"), ("oci-index", "ecr"),
                                ("docker-list", "ecr"), ("oci-manifest", "artifactory")):
            with self.subTest(case_id="REL-07.positive.{}.{}".format(media, registry)):
                fixture = artifact_fixture(media, registry)
                expected = {"repository_generation_sha256": HC(fixture["doc"]["repository_generation"])}
                self.assertEqual(sc._artifact_security(binder, **fixture), expected)

        def set_path(fixture, path, value):
            target = fixture
            for key in path[:-1]:
                target = target[key]
            target[path[-1]] = value

        mutations = {
            "receipt_reused": ("oci-manifest", ("doc", "attestation_documents", "cyclonedx",
                                                "verification_receipt_sha256"), "6" * 64),
            "other_predicate": ("oci-manifest", ("doc", "attestation_documents", "cyclonedx", "predicate_type"), "spdx"),
            "manifest_repository": ("oci-manifest", ("doc", "manifest_document", "repository"),
                                    app_repo("ecr", "dbt")),
            "descriptor_size_bool": ("oci-manifest", None, None),
            "unreviewed_tree": ("oci-manifest", ("doc", "source_provenance_document", "build_tree"), "e" * 40),
            "issuer": ("oci-manifest", ("doc", "signature_document", "issuer"), "https://issuer.example.invalid"),
            "expired": ("oci-manifest", ("doc", "valid_until"), "2026-12-01T12:10:00Z"),
            "verified_after_now": ("oci-manifest", ("doc", "signature_document", "verified_at"), "2026-12-01T12:11:00Z"),
            "verified_before_check": ("oci-manifest", ("doc", "signature_document", "verified_at"),
                                      "2026-12-01T12:04:00Z"),
            "index_duplicate_descriptor": ("oci-index", None, None),
            "receipt_repository": ("oci-manifest", None, None),
            "mirror_comparison_on_ecr": ("oci-manifest", ("bundle", "comparisons"), {"E135": {"repository": "x"}}),
            "security_digest": ("oci-manifest", ("security", "security_observation_sha256"), "0" * 64),
        }
        for case, (media, path, value) in mutations.items():
            with self.subTest(case_id="REL-07.refused." + case):
                fixture = artifact_fixture(media)
                sha = fixture["doc"]["manifest_document"]["manifest_raw_sha256"]
                if case == "descriptor_size_bool":
                    fixture["documents"][sha]["config"]["size"] = True
                elif case == "index_duplicate_descriptor":
                    fixture["documents"][sha]["manifests"].append(dict(fixture["documents"][sha]["manifests"][0]))
                elif case == "receipt_repository":
                    fixture["documents"]["7" * 64]["repository"] = app_repo("ecr", "dbt")
                else:
                    set_path(fixture, path, value)
                self.assertCode("INVALID_SELECTION", sc._artifact_security, binder, **fixture)

    def test_inspect_never_activates(self):
        """REL-10: every public result of a valid request is BLOCKED and inactive; require never authorizes."""
        argo, ref = reference(changes=ARGO_K), reference()
        for case, ref_, operation, app, purpose, inputs in (
                ("static", ref, "image-static", "sample-api", "synthetic-app", image_inputs(ref)),
                ("deploy", ref, "image-deploy", "sample-api", "synthetic-app", image_inputs(ref, deploy=True)),
                ("render", argo, "release-render", "sample-api", "synthetic-app", release_inputs(argo)),
                ("argo", argo, "argo-render", "sample-api", "synthetic-app", argo_inputs())):
            with self.subTest(case_id="REL-10." + case):
                for inputs_ in (None, inputs):
                    result = inspect(ref_, operation, app, purpose, inputs_)
                    self.assertEqual((result["status"], result["activation_permitted"]), ("BLOCKED", False))
                    self.assertNotIn("comparison_kind", result)
                with self.assertRaises(ValueError) as caught:
                    sc.require_trusted_selection(ref_, expected_scope=make_scope(), operation=operation, app=app,
                                                 purpose=purpose, operation_inputs=inputs)
                self.assertNotEqual(str(caught.exception), "SELECTION_BOUND_OFFLINE")
                self.assertIn(str(caught.exception), {"CURRENT_SECURITY_OBSERVATION_REQUIRED",
                                                      "B10_TRUSTED_SELECTION_PENDING"})

    def test_prebuild_identity(self):
        """REL-11: registry, runner and publish-role readbacks bound to repo, digest-free pre-build state."""
        binder = sc._binder()
        for registry in ("ecr", "artifactory"):
            with self.subTest(case_id="REL-11.positive." + registry):
                fixture = build_fixture(registry)
                expected = {"repository_generation_sha256": HC(fixture["doc"]["producer"])}
                self.assertEqual(sc._build_security(binder, **fixture), expected)
        ecr = {
            "issuer_url": ("doc", "builder_readback", "provider_url", "https://issuer.example.invalid"),
            "subject_environment": None,
            "workflow_ref": ("doc", "runner_readback", "workflow_ref",
                             "owner/repo/.github/workflows/other.yml@refs/heads/main"),
            "repository_name": ("doc", "repository_readback", "repository_name", "demo-dev-ecr-dbt"),
            "role_environment": ("doc", "builder_readback", "role_arn",
                                 "arn:aws:iam::999999999999:role/demo-stg-role-github-publish"),
            "same_snapshot": ("doc", "producer", "builder_snapshot_sha256", "1" * 64),
            "locked_overlap": ("doc", "repository_readback", "locked_repository_arns",
                               ["arn:aws:ecr:ca-central-1:999999999999:repository/demo-dev-ecr-synthetic-app"]),
            "client_ids": ("doc", "builder_readback", "client_ids", ["sts.amazonaws.com", "other"]),
            "session_duration": ("doc", "builder_readback", "max_session_duration", 7200),
            "review_expired": ("doc", "approval_binding", "valid_until", "2026-12-01T12:10:00Z"),
            "checkout_commit": ("doc", "runner_readback", "checkout_commit", "e" * 40),
            "runner_environment": ("doc", "runner_readback", "environment", "image-publish-stg"),
            "repository_id_zero": ("doc", "runner_readback", "repository_id", "018"),
            "inline_grant": None,
        }
        jfrog = {
            "permissive": ("doc", "builder_readback", "permissive_configuration", True),
            "mirror_is_local": ("doc", "repository_readback", "mirror_key", "demo-dev-docker-local"),
            "lifetime_low": ("doc", "builder_readback", "token_lifetime_seconds", 299),
            "lifetime_bool": ("doc", "builder_readback", "token_lifetime_seconds", True),
            "group_admin": ("doc", "builder_readback", "group_admin_privileges", True),
            "extra_action": ("doc", "builder_readback", "permission_targets",
                             {"demo-dev-docker-local": {"include": ["**"],
                                                        "actions": ["READ", "WRITE", "ANNOTATE", "DELETE"]}}),
            "audience": ("doc", "builder_readback", "audience", "jfrog-demo-stg"),
            "host": ("doc", "repository_readback", "host", "mirror.example.invalid"),
        }
        for registry, mutations in (("ecr", ecr), ("artifactory", jfrog)):
            for case, mutation in mutations.items():
                with self.subTest(case_id="REL-11.refused.{}.{}".format(registry, case)):
                    fixture = build_fixture(registry)
                    if case == "subject_environment":
                        statement = fixture["documents"]["8" * 64]["Statement"][0]
                        statement["Condition"]["StringEquals"]["token.actions.githubusercontent.com:sub"] = [
                            "repo:owner/repo:environment:image-publish-stg"]
                    elif case == "inline_grant":
                        fixture["documents"]["9" * 64]["Statement"][0]["Action"].append("ecr:DeleteRepository")
                    else:
                        *path, key, value = mutation
                        target = fixture
                        for part in path:
                            target = target[part]
                        target[key] = value
                    self.assertCode("INVALID_SELECTION", sc._build_security, binder, **fixture)


# --------------------------------------------------------------------------- managed Argo

def bound_edge(edge, payload, root, **changes):
    envelope = {"source_commit": PC, "source_tree": PT,
                "state_identity": {"backend_kind": "LOCAL", "scope": make_scope(), "state_key": root + "/dev"},
                "producer": {"root": root}, "consumer": {"root": "selection"}, "deployment_scope": make_scope(),
                "resource_scope": make_scope(), "payload": payload}
    envelope.update(changes.pop("envelope", {}))
    raw = canon(envelope)
    identity = {"status": "READY_OFFLINE", "envelope_raw_sha256": H(raw), "source_commit": PC, "source_tree": PT,
                "state_identity": envelope["state_identity"], "producer": {"root": root},
                "consumer": {"root": "selection"}, "payload_sha256": HC(payload)}
    identity.update(changes)
    return raw, identity


ARGO_PAYLOADS = {
    "E055": ("platform", {"cluster_arn": ARN, "cluster_name": "demo-dev-eks",
                          "oidc_provider_arn": "arn:aws:iam::999999999999:oidc-provider/"
                                               "oidc.eks.ca-central-1.amazonaws.com/id/ABCDEF0123"}),
    "E057": ("platform-addons", {"cluster_arn": ARN}),
    "E058": ("platform-addons", {"admission_policies": ["demo-argo-workload-destinations"],
                                 "bindings": ["demo-argo-workload-destinations"], "evidence_refs": ["EV-POLICY-1"],
                                 "rbac_sha256": "e" * 64}),
    "E059": ("platform-addons", {"state": "READY"}),
    "E060": ("platform-addons", {"namespace": "argocd", "projects": ["workloads"], "evidence_refs": ["EV-ARGO-1"],
                                 "capability_type": "ARGOCD", "capability_generation": 7,
                                 "capability_arn": CAPABILITY_ARN, "reader_id": "argo-reader-01"}),
}


class ArgoReadback(Guarded):
    @classmethod
    def setUpClass(cls):
        cls.workloads = load("_n05_render_workloads", "scripts/platform-bootstrap/render_workloads.py")
        cls.reader = load("_n05_argo_reader", "cicd/readers/argo_capability_reader.py")

    def test_fixed_destination_and_contract(self):
        """ARGO-01."""
        with self.subTest(case_id="ARGO-01.destination"):
            self.assertEqual(sc.eks_destination(make_scope()), ARN)
            for change in ({"account_id": "000000000000"}, {"environment": "stg", "account_id": "888888888888"},
                           {"region": "us-east-1"}, {"partition": "aws-cn"}, {"account_id": "99999999999"}):
                self.assertCode("INVALID_SELECTION", sc.eks_destination, dict(make_scope(), **change))
        with self.subTest(case_id="ARGO-01.contract"):
            inventory, project, boundary, candidate, identity = self.workloads.load_contract(_identity=True)
            self.assertIs(candidate, False)
            self.assertEqual((project["status"], project["allowed_workload_namespaces"]),
                             ("BLOCKED", ["${project}-app", "${project}-data"]))
            files = {"inventory_sha256": "kubernetes/platform-bootstrap/inventory.json",
                     "contract_sha256": "kubernetes/gitops/projects/m2a-workloads.json",
                     "boundary_sha256": "kubernetes/platform-bootstrap/policies/m2a-bootstrap-boundary.json"}
            self.assertEqual(identity, {k: H((ROOT / v).read_bytes()) for k, v in files.items()})
        with self.subTest(case_id="ARGO-01.kinds"):
            used = set()
            for path in sorted((ROOT / "kubernetes/apps").rglob("*.yaml")):
                for document in re.split(r"(?m)^---[ \t]*$", path.read_text(encoding="utf-8")):
                    api = re.findall(r"(?m)^apiVersion:[ \t]*(\S+)", document)
                    kind = re.findall(r"(?m)^kind:[ \t]*(\S+)", document)
                    self.assertEqual(len(api), len(kind), path)
                    used |= {(a.rpartition("/")[0], k) for a, k in zip(api, kind)
                             if not a.startswith("kustomize.config.k8s.io/")}
            self.assertEqual(used, {(k["group"], k["kind"]) for k in inventory["workload_resource_kinds"]})
        with self.subTest(case_id="ARGO-01.namespaces"):
            allowed = self.workloads.allowed_namespaces
            self.assertEqual(allowed({"allowed_workload_namespaces": ["${project}-app", "${project}-data"]}, "demo"),
                             ["demo-app", "demo-data"])
            with self.assertRaises(ValueError) as caught:
                allowed({"allowed_workload_namespaces": None}, "demo")
            self.assertEqual(str(caught.exception), "C3 contract BLOCKED: allowed_workload_namespaces is null "
                                                    "(use --contract with a reviewed candidate)")
            for values in (["${project}-app", "${project}-app"], ["default"], ["kube-demo"]):
                with self.assertRaises(ValueError) as caught:
                    allowed({"allowed_workload_namespaces": values}, "demo")
                self.assertEqual(str(caught.exception), "allowed_workload_namespaces must be exact namespace names")

    def test_e060_reader_binding(self):
        """ARGO-02 (split): the raw envelope, identity and payload binding of E055/E057/E058/E059/E060 only."""
        binder = sc._binder()

        def bind(edge, **changes):
            root, payload = ARGO_PAYLOADS[edge]
            raw, identity = bound_edge(edge, copy.deepcopy(payload), root, **changes)
            observation = {"roots": {"platform-addons": {"envelopes": {edge: raw}}}}
            bundle = {"scope": make_scope(), "edges": {edge: identity}}
            return sc._bound_payload(binder, observation, bundle, edge)

        for edge, (_, payload) in ARGO_PAYLOADS.items():
            with self.subTest(case_id="ARGO-02.binding." + edge):
                self.assertEqual(bind(edge), payload)
        refusals = {
            "raw_digest": ("E060", dict(envelope_raw_sha256="0" * 64)),
            "not_ready": ("E060", dict(status="BLOCKED")),
            "source_commit": ("E057", dict(source_commit="e" * 40)),
            "payload_digest": ("E058", dict(payload_sha256="0" * 64)),
            "platform_root_for_E055": ("E055", dict(envelope={"producer": {"root": "platform-addons"}},
                                                    producer={"root": "platform-addons"})),
            "addons_root_for_E060": ("E060", dict(envelope={"producer": {"root": "platform"}},
                                                  producer={"root": "platform"})),
            "foreign_deployment_scope": ("E059", dict(envelope={"deployment_scope": make_scope("stg")})),
        }
        for case, (edge, changes) in refusals.items():
            with self.subTest(case_id="ARGO-02.refused." + case):
                self.assertCode("INVALID_SELECTION", bind, edge, **changes)
        # A payload changed after its identity was recorded no longer binds (one field per case).
        for case, change in (("generation_bool", {"capability_generation": True}),
                             ("namespace", {"namespace": "argo"}),
                             ("duplicate_projects", {"projects": ["workloads", "workloads"]}),
                             ("foreign_arn", {"capability_arn": CAPABILITY_ARN.replace("999999999999", "888888888888")})):
            with self.subTest(case_id="ARGO-02.unbound_payload." + case):
                root, payload = ARGO_PAYLOADS["E060"]
                raw, identity = bound_edge("E060", dict(payload, **change), root)
                identity["payload_sha256"] = HC(payload)
                observation = {"roots": {"platform-addons": {"envelopes": {"E060": raw}}}}
                self.assertCode("INVALID_SELECTION", sc._bound_payload, binder, observation,
                                {"scope": make_scope(), "edges": {"E060": identity}}, "E060")

    def test_capability_reader_contract(self):
        """ARGO-03: read calls only, through a fake run adapter."""
        calls = []
        responses = [{"capability": {"arn": CAPABILITY_ARN, "type": "ARGOCD",
                                     "configuration": {"argoCd": {"namespace": "argocd"}}}},
                     {"items": [{"metadata": {"name": "workloads"}}, {"metadata": {"name": "demo"}}]}]

        def fake_run(command):
            calls.append(list(command))
            return copy.deepcopy(responses[len(calls) - 1])

        with mock.patch.object(self.reader, "run", side_effect=fake_run):
            result = self.reader.collect("demo-dev-eks", "demo", 7, ["EV-B01", "EV-A01", "EV-B01"], "argo-reader-01")
        self.assertEqual(calls, [["aws", "eks", "describe-capability", "--cluster-name", "demo-dev-eks",
                                  "--capability-name", "demo", "--output", "json"],
                                 ["kubectl", "get", "appprojects.argoproj.io", "--namespace", "argocd", "-o", "json"]])
        self.assertEqual(result, {"capability_arn": CAPABILITY_ARN, "capability_type": "ARGOCD",
                                  "capability_generation": 7, "namespace": "argocd", "projects": ["demo", "workloads"],
                                  "evidence_refs": ["EV-A01", "EV-B01"], "reader_id": "argo-reader-01"})
        with self.subTest(case_id="ARGO-03.interface"):
            catalog = sc._binder().catalog()
            self.assertEqual(catalog[1]["argo-readiness"], 2)
            admitted = catalog[5]["argo-readiness"]
            admitted(result)
            for name in result:
                with self.assertRaises(ValueError, msg=name):
                    admitted({key: value for key, value in result.items() if key != name})
            for change in ({"capability_type": "ACK"}, {"capability_generation": 0}, {"reader_id": "X"}):
                with self.assertRaises(ValueError, msg=change):
                    admitted({**result, **change})
        with self.subTest(case_id="ARGO-03.first_read_fails"):
            calls.clear()

            def failing(command):
                calls.append(list(command))
                raise RuntimeError("aws eks failed")

            with mock.patch.object(self.reader, "run", side_effect=failing):
                with self.assertRaises(RuntimeError):
                    self.reader.collect("demo-dev-eks", "demo", 7, ["EV-A"], "argo-reader-01")
            self.assertEqual(len(calls), 1)
        with self.subTest(case_id="ARGO-03.cli_generation"):
            with mock.patch.object(self.reader, "run") as run, contextlib.redirect_stderr(io.StringIO()):
                with self.assertRaises(SystemExit):
                    self.reader.main(["--reader-id", "argo-reader-01", "--cluster-name", "demo-dev-eks",
                                      "--capability-name", "demo", "--generation", "0", "--evidence-ref", "EV-A01"])
                run.assert_not_called()


class ArgoAdmission(Guarded):
    @classmethod
    def setUpClass(cls):
        cls.workloads = load("_n05_render_workloads_admission", "scripts/platform-bootstrap/render_workloads.py")

    def test_exact_policy_binding(self):
        """ARGO-04."""
        validation = ('has(object.spec.destination) && !has(object.spec.destination.name) && '
                      'has(object.spec.destination.server) && object.spec.destination.server == "SERVER" && '
                      'has(object.spec.destination.namespace) && object.spec.destination.namespace in '
                      '["demo-app", "demo-data"]')

        def expected(server):
            policy = {
                "apiVersion": "admissionregistration.k8s.io/v1", "kind": "ValidatingAdmissionPolicy",
                "metadata": {"name": "demo-argo-workload-destinations", "labels": {"part": "demo"}},
                "spec": {"failurePolicy": "Fail",
                         "matchConstraints": {"resourceRules": [{"apiGroups": ["argoproj.io"], "apiVersions": ["*"],
                                                                 "operations": ["CREATE", "UPDATE"],
                                                                 "resources": ["applications"]}]},
                         "matchConditions": [{"name": "workloads-project",
                                              "expression": 'has(object.spec) && has(object.spec.project) && '
                                                            'object.spec.project == "workloads"'}],
                         "validations": [{"expression": validation.replace("SERVER", server),
                                          "message": "workloads Applications must target the managed cluster and an "
                                                     "allowed workload namespace"}]}}
            binding = {"apiVersion": "admissionregistration.k8s.io/v1", "kind": "ValidatingAdmissionPolicyBinding",
                       "metadata": {"name": "demo-argo-workload-destinations", "labels": {"part": "demo"}},
                       "spec": {"policyName": "demo-argo-workload-destinations", "validationActions": ["Deny"],
                                "matchResources": {"namespaceSelector": {
                                    "matchLabels": {"kubernetes.io/metadata.name": "argocd"}}}}}
            return policy, binding

        admission = self.workloads.destination_admission
        result = admission("demo", "workloads", "argocd", ARN, ["demo-app", "demo-data"], {"part": "demo"})
        self.assertEqual(result, expected(ARN))
        with self.subTest(case_id="ARGO-04.server_only_changes_literal"):
            other = ARN.replace("999999999999", "888888888888")
            policy, binding = admission("demo", "workloads", "argocd", other, ["demo-app", "demo-data"],
                                        {"part": "demo"})
            self.assertEqual((policy, binding), expected(other))
            text = policy["spec"]["validations"][0]["expression"]
            self.assertNotIn(ARN, text)
            self.assertNotIn("kube-system", text)
            self.assertNotIn(".name ==", text)


# --------------------------------------------------------------------------- Flux

GVK_TABLE = {
    "v1/Namespace": "cluster", "rbac.authorization.k8s.io/v1/ClusterRole": "cluster",
    "rbac.authorization.k8s.io/v1/ClusterRoleBinding": "cluster",
    "policy.cert-manager.io/v1alpha1/CertificateRequestPolicy": "cluster",
    "awspca.cert-manager.io/v1beta1/AWSPCAClusterIssuer": "cluster",
    "policy.sigstore.dev/v1beta1/ClusterImagePolicy": "cluster",
    "v1/ServiceAccount": "namespaced", "v1/Secret": "namespaced", "v1/ConfigMap": "namespaced",
    "v1/ResourceQuota": "namespaced", "v1/LimitRange": "namespaced", "rbac.authorization.k8s.io/v1/Role": "namespaced",
    "rbac.authorization.k8s.io/v1/RoleBinding": "namespaced", "batch/v1/CronJob": "namespaced",
    "networking.k8s.io/v1/NetworkPolicy": "namespaced", "cert-manager.io/v1/Certificate": "namespaced",
    "helm.toolkit.fluxcd.io/v2/HelmRelease": "namespaced", "kustomize.toolkit.fluxcd.io/v1/Kustomization": "namespaced",
    "notification.toolkit.fluxcd.io/v1beta3/Provider": "namespaced",
    "notification.toolkit.fluxcd.io/v1beta3/Alert": "namespaced",
    "source.toolkit.fluxcd.io/v1/GitRepository": "namespaced", "source.toolkit.fluxcd.io/v1/OCIRepository": "namespaced",
}
# SA06 7.2: 47 rows, independently computed sha256 below; never produced by the code under test.
OWNERSHIP_TABLE = (
    ("policy.cert-manager.io/v1alpha1/CertificateRequestPolicy", None, ("demo-pca-end-entity",)),
    ("rbac.authorization.k8s.io/v1/ClusterRole", None, ("demo-pca-end-entity-use",)),
    ("rbac.authorization.k8s.io/v1/ClusterRoleBinding", None, ("demo-pca-end-entity-use",)),
    ("awspca.cert-manager.io/v1beta1/AWSPCAClusterIssuer", None, ("demo-pca",)),
    ("cert-manager.io/v1/Certificate", "kube-system", ("aws-load-balancer-controller-tls",)),
    ("policy.sigstore.dev/v1beta1/ClusterImagePolicy", None,
     ("demo-signed-application-images", "demo-mirrored-mesh-images")),
    ("v1/Namespace", None, ("istio-cni-system", "demo-registry-auth", "demo-app", "demo-data")),
    ("v1/ServiceAccount", "demo-registry-auth", ("registry-pull-refresher",)),
    ("v1/Secret", "demo-app", ("demo-registry-pull",)),
    ("rbac.authorization.k8s.io/v1/Role", "demo-app", ("registry-pull-refresher",)),
    ("rbac.authorization.k8s.io/v1/RoleBinding", "demo-app", ("registry-pull-refresher",)),
    ("v1/Secret", "demo-data", ("demo-registry-pull",)),
    ("rbac.authorization.k8s.io/v1/Role", "demo-data", ("registry-pull-refresher",)),
    ("rbac.authorization.k8s.io/v1/RoleBinding", "demo-data", ("registry-pull-refresher",)),
    ("v1/Secret", "policy-controller", ("demo-registry-pull",)),
    ("rbac.authorization.k8s.io/v1/Role", "policy-controller", ("registry-pull-refresher",)),
    ("rbac.authorization.k8s.io/v1/RoleBinding", "policy-controller", ("registry-pull-refresher",)),
    ("v1/ConfigMap", "demo-registry-auth", ("registry-pull-refresher",)),
    ("batch/v1/CronJob", "demo-registry-auth", ("registry-pull-refresher",)),
    ("networking.k8s.io/v1/NetworkPolicy", "demo-registry-auth", ("registry-pull-refresher",)),
    ("helm.toolkit.fluxcd.io/v2/HelmRelease", "flux-system", ("karpenter",)),
    ("kustomize.toolkit.fluxcd.io/v1/Kustomization", "flux-system",
     ("demo-platform", "demo-tenancy", "demo-karpenter-nodes", "demo-app-release", "demo-app", "demo-data-release",
      "demo-data-workloads")),
    ("source.toolkit.fluxcd.io/v1/GitRepository", "flux-system", ("demo-platform",)),
    ("source.toolkit.fluxcd.io/v1/OCIRepository", "flux-system", ("karpenter",)),
    ("v1/ServiceAccount", "flux-system", ("demo-app-reconciler", "demo-data-reconciler", "demo-release-reconciler")),
    ("rbac.authorization.k8s.io/v1/Role", "demo-app", ("flux-reconciler",)),
    ("rbac.authorization.k8s.io/v1/RoleBinding", "demo-app", ("flux-reconciler",)),
    ("v1/ResourceQuota", "demo-app", ("workload-quota",)),
    ("v1/LimitRange", "demo-app", ("workload-defaults",)),
    ("rbac.authorization.k8s.io/v1/Role", "demo-data", ("flux-reconciler",)),
    ("rbac.authorization.k8s.io/v1/RoleBinding", "demo-data", ("flux-reconciler",)),
    ("v1/ResourceQuota", "demo-data", ("workload-quota",)),
    ("v1/LimitRange", "demo-data", ("workload-defaults",)),
    ("rbac.authorization.k8s.io/v1/Role", "flux-system", ("flux-release-substitutions",)),
    ("rbac.authorization.k8s.io/v1/RoleBinding", "flux-system", ("flux-release-substitutions",)),
)
OWNERSHIP_ROWS = [[gvk, ns, name, "protected-bootstrap"] for gvk, ns, names in OWNERSHIP_TABLE for name in names]
OWNERSHIP_SHA = "e6ebe8da659dec06dce1f1da03bf6d9e7049f9c29235cd19ce8e67fc2b4da408"
TENANCY_ITEMS = [
    ("v1", "ServiceAccount", "flux-system", "demo-app-reconciler"),
    ("rbac.authorization.k8s.io/v1", "Role", "demo-app", "flux-reconciler"),
    ("rbac.authorization.k8s.io/v1", "RoleBinding", "demo-app", "flux-reconciler"),
    ("v1", "ResourceQuota", "demo-app", "workload-quota"),
    ("v1", "LimitRange", "demo-app", "workload-defaults"),
    ("v1", "ServiceAccount", "flux-system", "demo-data-reconciler"),
    ("rbac.authorization.k8s.io/v1", "Role", "demo-data", "flux-reconciler"),
    ("rbac.authorization.k8s.io/v1", "RoleBinding", "demo-data", "flux-reconciler"),
    ("v1", "ResourceQuota", "demo-data", "workload-quota"),
    ("v1", "LimitRange", "demo-data", "workload-defaults"),
    ("v1", "ServiceAccount", "flux-system", "demo-release-reconciler"),
    ("rbac.authorization.k8s.io/v1", "Role", "flux-system", "flux-release-substitutions"),
    ("rbac.authorization.k8s.io/v1", "RoleBinding", "flux-system", "flux-release-substitutions"),
]
CATEGORY = {"v1/Namespace": "namespace_inventory", "rbac.authorization.k8s.io": "rbac_inventory",
            "policy.sigstore.dev": "policy_inventory", "policy.cert-manager.io": "policy_inventory",
            "networking.k8s.io/v1/NetworkPolicy": "policy_inventory"}
LABEL = "platform.example.invalid/owner"


def category_of(gvk):
    group = gvk.rsplit("/", 1)[0].rpartition("/")[0]
    return CATEGORY.get(gvk) or CATEGORY.get(group) or "protected_bootstrap"


def row_key(row):
    return (row[0], row[1] or "", row[2], row[3])


def bootstrap_fixture():
    """Independent bootstrap observation for _bootstrap_security (FLX-01, FLX-03)."""
    items = [{"gvk": gvk, "namespace": ns, "name": name, "owner": owner, "uid": "uid-%03d" % index,
              "spec_sha256": HC({"row": index})} for index, (gvk, ns, name, owner) in enumerate(OWNERSHIP_ROWS)]
    inventories = {k: [] for k in ("namespace_inventory", "rbac_inventory", "policy_inventory", "protected_bootstrap")}
    for item in items:
        inventories[category_of(item["gvk"])].append(item)
    platform, addons = ARGO_PAYLOADS["E055"], ARGO_PAYLOADS["E057"]
    e055_raw, e055 = bound_edge("E055", platform[1], platform[0])
    e057_raw, e057 = bound_edge("E057", addons[1], addons[0])
    mirror = {"repository": "demo-dev-ecr-mirror-istio", "digest": D1}
    hashes = {"parameters_sha256": "1" * 64, "contract_sha256": "2" * 64, "inventory_sha256": "3" * 64,
              "boundary_sha256": "4" * 64}
    doc = {"schema_version": 1, "kind": "flux-bootstrap-security-observation-v1", "scope": make_scope(),
           "consumer_commit": C, "consumer_tree": T1, "selection_payload_sha256": "5" * 64,
           "profile_binding_sha256": "6" * 64, "bundle_sha256": "7" * 64, **hashes,
           "cluster_identity_document": {"cluster_arn": ARN, "cluster_uid": "cluster-uid-01",
                                         "issuer": "https://oidc.eks.ca-central-1.amazonaws.com/id/ABCDEF0123",
                                         "api_endpoint_identity_sha256": "8" * 64, "owner_review_sha256": "9" * 64},
           "locked_mirror_document": mirror,
           **{k + "_document": v for k, v in inventories.items()},
           "ownership_document": {HC([i["gvk"], i["namespace"], i["name"]]): i for i in items},
           "checked_at": "2026-12-01T12:05:00Z", "valid_until": "2026-12-01T12:20:00Z"}
    return dict(doc=doc, inputs=dict(hashes, expected_ownership_sha256=OWNERSHIP_SHA), now=T,
                bundle={"scope": make_scope(), "comparisons": {},
                        "edges": {"E055": e055, "E057": e057, "E056": {"payload_sha256": HC(mirror)}}},
                raw={"roots": {"platform-addons": {"envelopes": {"E055": e055_raw, "E057": e057_raw}}}})


class FluxOwnership(Guarded):
    @classmethod
    def setUpClass(cls):
        cls.tenancy = load("_n05_render_flux_tenancy", "scripts/platform-bootstrap/render_flux_tenancy.py")
        cls.reader = load("_n05_flux_reader", "cicd/readers/flux_bootstrap_reader.py")

    def test_gvk_and_scope_table(self):
        """FLX-01."""
        self.assertEqual(dict(sc.FLUX_BOOTSTRAP_GVK), GVK_TABLE)
        binder = sc._binder()
        with self.subTest(case_id="FLX-01.positive"):
            fixture = bootstrap_fixture()
            self.assertIsNone(sc._bootstrap_security(binder, **copy.deepcopy(fixture)))

        def item(fixture, gvk, name):
            return next(i for key in ("namespace_inventory", "rbac_inventory", "policy_inventory", "protected_bootstrap")
                        for i in fixture["doc"][key + "_document"] if (i["gvk"], i["name"]) == (gvk, name))

        cases = {
            "invalid_gvk": ("v1/ConfigMap", "registry-pull-refresher", "gvk", "v1/Pod", "INVALID_SELECTION"),
            "cluster_empty_namespace": ("v1/Namespace", "demo-app", "namespace", "", "INVALID_SELECTION"),
            "namespaced_null": ("v1/ConfigMap", "registry-pull-refresher", "namespace", None, "INVALID_SELECTION"),
            "namespaced_whitespace": ("v1/ConfigMap", "registry-pull-refresher", "namespace", " demo-registry-auth",
                                      "INVALID_SELECTION"),
            "null_uid": ("batch/v1/CronJob", "registry-pull-refresher", "uid", None, "INVALID_SELECTION"),
            "short_spec_hash": ("batch/v1/CronJob", "registry-pull-refresher", "spec_sha256", "a" * 63,
                                "INVALID_IDENTITY"),
        }
        for case, (gvk, name, field, value, code) in cases.items():
            with self.subTest(case_id="FLX-01.refused." + case):
                fixture = copy.deepcopy(bootstrap_fixture())
                item(fixture, gvk, name)[field] = value
                self.assertCode(code, sc._bootstrap_security, binder, **fixture)
        with self.subTest(case_id="FLX-01.refused.duplicate_triple"):
            fixture = copy.deepcopy(bootstrap_fixture())
            twin = dict(item(fixture, "v1/ConfigMap", "registry-pull-refresher"), uid="uid-twin")
            fixture["doc"]["protected_bootstrap_document"].append(twin)
            self.assertCode("INVALID_SELECTION", sc._bootstrap_security, binder, **fixture)
        for case, row, code in ((
                "empty_name", ["v1/Secret", "demo-app", "", "protected-bootstrap"], "OWNERSHIP_ROW"),
                ("padded_namespace", ["v1/Secret", " demo-app", "x", "protected-bootstrap"], "OWNERSHIP_ROW"),
                ("null_owner", ["v1/Secret", "demo-app", "x", None], "OWNERSHIP_ROW"),
                ("short_row", ["v1/Secret", "demo-app", "x"], "OWNERSHIP_ROW")):
            with self.subTest(case_id="FLX-01.ownership_row." + case):
                self.assertCode(code, sc.ownership_sha256, [OWNERSHIP_ROWS[0], row])
        with self.subTest(case_id="FLX-01.ownership_empty"):
            self.assertCode("OWNERSHIP_DUPLICATE", sc.ownership_sha256, [])

    def test_template_ownership_exact_both_directions(self):
        """FLX-02."""
        self.assertEqual(len(OWNERSHIP_ROWS), 47)
        self.assertEqual(sc.ownership_sha256(OWNERSHIP_ROWS), OWNERSHIP_SHA)
        self.assertEqual(sc.ownership_sha256(list(reversed(OWNERSHIP_ROWS))), OWNERSHIP_SHA)
        items = [{"apiVersion": api, "kind": kind, "metadata": {"name": name, "namespace": ns}}
                 for api, kind, ns, name in TENANCY_ITEMS]
        for registry in ("ecr", "artifactory"):
            with self.subTest(case_id="FLX-02.template." + registry):
                rows = self.tenancy.expected_ownership(project_name="demo", registry=registry,
                                                       policy_controller_namespace="policy-controller",
                                                       namespaces=["demo-app", "demo-data"], items=copy.deepcopy(items),
                                                       owner="protected-bootstrap")
                self.assertEqual(sorted(rows, key=row_key), sorted(OWNERSHIP_ROWS, key=row_key))
                self.assertEqual(sc.ownership_sha256(rows), OWNERSHIP_SHA)
        with self.subTest(case_id="FLX-02.registry"):
            self.assertCode("REGISTRY_SELECTION", self.tenancy.expected_ownership, project_name="demo",
                            registry="gcr", policy_controller_namespace="policy-controller",
                            namespaces=["demo-app", "demo-data"], items=items, owner="protected-bootstrap")
        changed = {
            "missing": OWNERSHIP_ROWS[1:],
            "extra": OWNERSHIP_ROWS + [["v1/ConfigMap", "flux-system", "extra", "protected-bootstrap"]],
            "owner": [OWNERSHIP_ROWS[0][:3] + ["tenant"]] + OWNERSHIP_ROWS[1:],
        }
        for case, rows in changed.items():
            with self.subTest(case_id="FLX-02.digest_differs." + case):
                self.assertNotEqual(sc.ownership_sha256(rows), OWNERSHIP_SHA)
        with self.subTest(case_id="FLX-02.duplicate_with_other_owner"):
            self.assertCode("OWNERSHIP_DUPLICATE", sc.ownership_sha256,
                            OWNERSHIP_ROWS + [OWNERSHIP_ROWS[5][:3] + ["tenant"]])

    def test_reader_and_bootstrap_receipts(self):
        """FLX-03: reader through a fake list adapter, then the bootstrap ownership comparison."""
        objects = {}
        for index, (gvk, ns, name, owner) in enumerate(OWNERSHIP_ROWS):
            api, kind = gvk.rsplit("/", 1)
            metadata = {"name": name, "uid": "uid-%03d" % index, "labels": {LABEL: owner}}
            if ns is not None:
                metadata["namespace"] = ns
            obj = {"apiVersion": api, "kind": kind, "metadata": metadata, "status": {"ignored": True}}
            if gvk == "v1/Secret":
                obj.update(type="kubernetes.io/dockerconfigjson", data={".dockerconfigjson": "c3ludGhldGlj"})
            else:
                obj["spec"] = {"row": index}
            objects.setdefault(gvk, []).append(obj)
        calls = []

        def fake_list(gvk, label_key):
            calls.append((gvk, label_key))
            return copy.deepcopy(objects.get(gvk, []))

        def reader_hash(gvk, obj):
            body = ({"type": obj["type"], "keys": sorted(obj["data"])} if gvk == "v1/Secret"
                    else {k: v for k, v in obj.items() if k not in ("metadata", "status")})
            return HC(body)

        with mock.patch.object(self.reader, "list_objects", side_effect=fake_list):
            result = self.reader.collect(LABEL)
        self.assertEqual(calls, [(gvk, LABEL) for gvk in sorted(GVK_TABLE)])
        expected = {k + "_document": [] for k in ("namespace_inventory", "rbac_inventory", "policy_inventory",
                                                  "protected_bootstrap")}
        ownership = {}
        for gvk in sorted(objects):
            for obj in objects[gvk]:
                item = {"gvk": gvk, "namespace": obj["metadata"].get("namespace"), "name": obj["metadata"]["name"],
                        "owner": "protected-bootstrap", "uid": obj["metadata"]["uid"],
                        "spec_sha256": reader_hash(gvk, obj)}
                expected[category_of(gvk) + "_document"].append(item)
                ownership[HC([gvk, item["namespace"], item["name"]])] = item
        for rows in expected.values():
            rows.sort(key=lambda i: (i["gvk"], i["namespace"] or "", i["name"]))
        expected["ownership_document"] = ownership
        self.assertEqual(result, expected)
        with self.subTest(case_id="FLX-03.duplicate"):
            twice = {"v1/ConfigMap": objects["v1/ConfigMap"] * 2}
            with mock.patch.object(self.reader, "list_objects",
                                   side_effect=lambda gvk, label: copy.deepcopy(twice.get(gvk, []))):
                with self.assertRaises(ValueError) as caught:
                    self.reader.collect(LABEL)
            self.assertEqual(str(caught.exception), "duplicate object v1/ConfigMap registry-pull-refresher")
        with self.subTest(case_id="FLX-03.secret_hash"):
            secret = {"type": "Opaque", "data": {"a": "one", "b": "two"}, "metadata": {"name": "x"}}
            same = dict(secret, data={"a": "changed", "b": "also"})
            renamed = dict(secret, data={"a": "one", "c": "two"})
            self.assertEqual(self.reader.spec_sha256("v1/Secret", secret), self.reader.spec_sha256("v1/Secret", same))
            self.assertNotEqual(self.reader.spec_sha256("v1/Secret", secret),
                                self.reader.spec_sha256("v1/Secret", renamed))
            config = {"spec": {"a": 1}, "metadata": {"name": "x"}, "status": {"s": 1}}
            self.assertEqual(self.reader.spec_sha256("v1/ConfigMap", config),
                             self.reader.spec_sha256("v1/ConfigMap", dict(config, metadata={"name": "y"}, status={})))
            self.assertNotEqual(self.reader.spec_sha256("v1/ConfigMap", config),
                                self.reader.spec_sha256("v1/ConfigMap", dict(config, spec={"a": 2})))
        with self.subTest(case_id="FLX-03.category"):
            self.assertEqual({gvk: self.reader.category(gvk) for gvk in GVK_TABLE},
                             {gvk: category_of(gvk) for gvk in GVK_TABLE})
        binder = sc._binder()
        with self.subTest(case_id="FLX-03.owner_only_change"):
            fixture = copy.deepcopy(bootstrap_fixture())
            # The inventory item and its ownership_document entry are the same object, so UID, index and hash
            # stay consistent; only the owner differs from the independent expected set.
            fixture["doc"]["policy_inventory_document"][0]["owner"] = "tenant"
            self.assertCode("BOOTSTRAP_OWNERSHIP_MISMATCH", sc._bootstrap_security, binder, **fixture)
        with self.subTest(case_id="FLX-03.expected_mismatch"):
            fixture = copy.deepcopy(bootstrap_fixture())
            fixture["inputs"]["expected_ownership_sha256"] = "0" * 64
            self.assertCode("BOOTSTRAP_OWNERSHIP_MISMATCH", sc._bootstrap_security, binder, **fixture)
        for case, mutate in (
                ("ownership_index_missing", lambda f: f["doc"]["ownership_document"].popitem()),
                ("parameters", lambda f: f["inputs"].update(parameters_sha256="0" * 64)),
                ("mirror_comparison", lambda f: f["bundle"]["comparisons"].update(E135={})),
                ("cluster_arn", lambda f: f["doc"]["cluster_identity_document"].update(
                    cluster_arn=ARN.replace("999999999999", "888888888888"))),
                ("locked_mirror", lambda f: f["doc"]["locked_mirror_document"].update(digest="sha256:" + "2" * 64)),
                ("expired", lambda f: f["doc"].update(valid_until="2026-12-01T12:10:00Z"))):
            with self.subTest(case_id="FLX-03.refused." + case):
                fixture = copy.deepcopy(bootstrap_fixture())
                mutate(fixture)
                self.assertCode("INVALID_SELECTION", sc._bootstrap_security, binder, **fixture)

    def test_renderer_restrictions(self):
        """FLX-04: render reaches the flux-tenancy gate with exact inputs and returns no items."""
        flux = reference(changes=FLUX_K)
        files = {"contract_sha256": "kubernetes/gitops/projects/m2a-workloads.json",
                 "inventory_sha256": "kubernetes/platform-bootstrap/inventory.json",
                 "boundary_sha256": "kubernetes/platform-bootstrap/policies/m2a-bootstrap-boundary.json"}
        expected_inputs = {**{k: H((ROOT / v).read_bytes()) for k, v in files.items()}, "project": "demo",
                           "gitops": "flux_cd",
                           "parameters_sha256": H((ROOT / "kubernetes/gitops/flux/tenancy.parameters.json").read_bytes()),
                           "expected_ownership_sha256": OWNERSHIP_SHA}

        def render(ref=flux, project="demo", controller="policy-controller"):
            return self.tenancy.render(project_name=project, policy_controller_namespace=controller, reference=ref,
                                       expected_scope=make_scope())

        with mock.patch.object(sc, "require_trusted_selection", wraps=sc.require_trusted_selection) as gate:
            self.assertCode("CURRENT_SECURITY_OBSERVATION_REQUIRED", render)
            gate.assert_called_once_with(flux, expected_scope=make_scope(), operation="flux-tenancy", app=None,
                                         purpose=None, operation_inputs=expected_inputs, observation=None, now=None,
                                         evidence_documents=None)
        for case, kwargs, code in (
                ("kustomize_off", dict(ref=reference(changes={"or": {"gitops": "flux_cd"}})), "KUSTOMIZE_REQUIRED"),
                ("argo_engine", dict(ref=reference(changes=ARGO_K)), "FLUX_SCOPE_REQUIRED"),
                ("project", dict(project="other"), "FLUX_SCOPE_REQUIRED")):
            with self.subTest(case_id="FLX-04." + case):
                with mock.patch.object(sc, "require_trusted_selection", wraps=sc.require_trusted_selection) as gate:
                    self.assertCode(code, render, **kwargs)
                    gate.assert_not_called()
        for controller in ("flux-system", "demo-app", "kube-policy", "default", "demo-registry-auth"):
            with self.subTest(case_id="FLX-04.controller." + controller):
                with mock.patch.object(sc, "require_trusted_selection", wraps=sc.require_trusted_selection) as gate:
                    self.assertCode("policy_controller_namespace must be a dedicated DNS label", render,
                                    controller=controller)
                    gate.assert_not_called()
        with self.subTest(case_id="FLX-04.rules_for"):
            kinds = [{"group": "apps", "kind": "Deployment"}, {"group": "", "kind": "Service"},
                     {"group": "apps", "kind": "StatefulSet"}, {"group": "networking.k8s.io", "kind": "Ingress"},
                     {"group": "networking.k8s.io", "kind": "NetworkPolicy"}]
            self.assertEqual(self.tenancy.rules_for(kinds, ["watch", "get"]), [
                {"apiGroups": [""], "resources": ["services"], "verbs": ["watch", "get"]},
                {"apiGroups": ["apps"], "resources": ["deployments", "statefulsets"], "verbs": ["watch", "get"]},
                {"apiGroups": ["networking.k8s.io"], "resources": ["ingresses", "networkpolicies"],
                 "verbs": ["watch", "get"]}])


if __name__ == "__main__":
    unittest.main()
