"""Offline tests for release_lock.py (pre-implementation pass 8; Batch 12A SA06 section 5: written, not run).

Batch 12A: every existing family and method is kept (ReleaseChain 9, Rendering 5,
RollbackAndPaths 5, ReleaseUnits 4) with exact error strings and unchanged inputs. The
public substitutions/render/generate paths are checked only up to the current gate: with a
correct chain and settings and no observation they raise
CURRENT_SECURITY_OBSERVATION_REQUIRED and write nothing. A rendered tree, a generated tree
and a native inventory after a transition are Batch 12B. Expected values are fixed literals,
never taken from the code under test. Every subprocess, socket and URL opener is forbidden.
Tests: NOT EXECUTED / Runtime: NOT VERIFIED / Activation: BLOCKED.
"""
import copy
import datetime
import hashlib
import json
import re
import tempfile
import unittest
from pathlib import Path
import sys
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import release_lock as rl  # noqa: E402

D1 = "sha256:" + "1" * 64
D2 = "sha256:" + "2" * 64
COMMIT = "a" * 40
IDENTITY = "https://github.com/owner/repo/.github/workflows/image-supply-chain.yml@refs/heads/main"
NOW = datetime.datetime(2026, 12, 12, tzinfo=datetime.timezone.utc)
REPO = Path(__file__).resolve().parents[2]
DEV_ACCOUNT = "999999999999"
CURRENT = "CURRENT_SECURITY_OBSERVATION_REQUIRED"


def ref(environment, digest, account="000000000000"):
    return "{}.dkr.ecr.ca-central-1.amazonaws.com/demo-{}-ecr-synthetic-app@{}".format(account, environment, digest)


SETTINGS = {"project": "demo", "vpc_cidr": "10.0.0.0/16", "backend_hostname": "api.example.invalid",
            "trust_domain": "cluster.local", "prometheus_release": "kps", "prometheus_namespace": "monitoring",
            "app_secret_arn": "arn:aws:secretsmanager:ca-central-1:999999999999:secret:/demo/app-AbCdEf"}

# Batch 12A selection fixtures (SA06 section 2): DEV scope demo/999999999999/ca-central-1.
DEV_SCOPE = {"project": "demo", "environment": "dev", "partition": "aws", "account_id": DEV_ACCOUNT,
             "region": "ca-central-1"}
OR = {"apm": "cloudwatch_application_signals", "log_analytics": "unselected", "gitops": "eks_argocd_capability",
      "artifact_registry": "amazon_ecr", "event_streaming": "amazon_msk", "metrics_storage": "self_managed_prometheus",
      "visualization": "self_managed_grafana", "secrets_management": "aws_secrets_manager",
      "relational_database": "rds_postgresql", "ai_search": "unselected", "siem": "unselected"}
AND = {"opentelemetry_adot": True, "prometheus_collector": True, "kustomize": False, "sonarqube": False,
       "trivy": True, "pagerduty": False}
OPT = {"vault_dynamic_credentials": False, "solarwinds_observability": False, "bmc_helix": False}
SAMPLE_COMPONENTS = ["components/secrets-aws", "components/metrics", "components/tracing"]
# Git blob ids of the committed DEV locks at the fixed base (SA06 section 5).
COMMITTED_BLOBS = {"sample-api": "2fd10d63fddd2bde62c7e9603b1c7447984cb264",
                   "data-workloads": "9878e5a7ccbdc53f75e85da83b5597c489373fed"}


def selection_reference(or_changes=None, and_changes=None, optional_changes=None):
    return {"cloud_provider": "aws", "scope": dict(DEV_SCOPE),
            "selection": {"interface_version": 1, "environment": "dev", "or": dict(OR, **(or_changes or {})),
                          "and": dict(AND, **(and_changes or {})), "optional": dict(OPT, **(optional_changes or {})),
                          "sha256": "b" * 64}}


ARGO = selection_reference(and_changes={"kustomize": True})
FLUX = selection_reference({"gitops": "flux_cd"}, {"kustomize": True})


def H(raw):
    return hashlib.sha256(raw).hexdigest()


def HC(value):
    return H(json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
                        allow_nan=False).encode("utf-8"))


def chain_of(locks, pretty=()):
    """(locks, raw hashes) of independently generated lock bytes; pretty selects indented bytes."""
    hashes = {}
    for environment in rl.ENVIRONMENTS:
        indent = 2 if environment in pretty else None
        hashes[environment] = H(json.dumps(locks[environment], indent=indent, sort_keys=True).encode("utf-8"))
    return locks, hashes


def empty_locks():
    return {e: rl.empty(e) for e in rl.ENVIRONMENTS}


class Checks(unittest.TestCase):
    def assertCode(self, code, call, *args, **kwargs):
        with self.assertRaises(ValueError) as caught:
            call(*args, **kwargs)
        self.assertEqual(str(caught.exception), code)

    def assertRelease(self, message, call, *args, **kwargs):
        with self.assertRaises(rl.ReleaseError) as caught:
            call(*args, **kwargs)
        self.assertEqual(str(caught.exception), message)


class Guarded(Checks):
    """Every external boundary fails the test; nothing here may run a command or open a socket."""

    def setUp(self):
        self.violations = []
        for target in ("subprocess.run", "subprocess.Popen", "subprocess.check_output",
                       "socket.create_connection", "urllib.request.urlopen"):
            patcher = mock.patch(target, side_effect=lambda *a, _t=target, **k: self.violations.append(_t))
            patcher.start()
            self.addCleanup(patcher.stop)
        self.addCleanup(lambda: self.assertEqual(self.violations, []))


class ReleaseChain(Checks):
    def test_empty_locks_are_valid(self):
        self.assertEqual(rl.validate(empty_locks()), [])

    def test_dev_stg_prod_chain(self):
        locks = empty_locks()
        locks["dev"] = rl.record(locks, "dev", ref("dev", D1), {"git_commit": COMMIT, "signature_identity": IDENTITY}, NOW)
        before = copy.deepcopy(locks)
        locks["stg"] = rl.record(locks, "stg", ref("stg", D1, "111111111111"), now=NOW)
        self.assertEqual({k: v for k, v in locks.items() if k != "stg"}, {k: v for k, v in before.items() if k != "stg"})
        locks["prod"] = rl.record(locks, "prod", ref("prod", D1, "222222222222"), now=NOW)
        self.assertEqual(rl.validate(locks), [])
        self.assertEqual(locks["prod"]["promoted_from"], {"environment": "stg", "digest": D1})
        self.assertEqual(locks["stg"], {
            "schema": "sample-api-release/v1", "status": "RELEASED", "environment": "stg", "registry": "ecr",
            "purpose": "synthetic-app",
            "image": {"ref": ref("stg", D1, "111111111111"), "digest": D1, "released_at": "2026-12-12T00:00:00Z"},
            "promoted_from": {"environment": "dev", "digest": D1}, "source": None, "history": []})

    def test_stg_refuses_unreleased_digest(self):
        locks = empty_locks()
        locks["dev"] = rl.record(locks, "dev", ref("dev", D1), {"git_commit": COMMIT, "signature_identity": IDENTITY}, NOW)
        before = copy.deepcopy(locks)
        self.assertRelease("stg:digest_not_released_in_dev", rl.record, locks, "stg",
                           ref("stg", D2, "111111111111"), now=NOW)
        self.assertEqual(locks, before)

    def test_prod_cannot_skip_stg(self):
        locks = empty_locks()
        locks["dev"] = rl.record(locks, "dev", ref("dev", D1), {"git_commit": COMMIT, "signature_identity": IDENTITY}, NOW)
        before = copy.deepcopy(locks)
        self.assertRelease("prod:digest_not_released_in_stg", rl.record, locks, "prod",
                           ref("prod", D1, "222222222222"), now=NOW)
        self.assertEqual(locks, before)

    def test_wrong_repository_and_tag_refused(self):
        locks = empty_locks()
        self.assertRelease("dev:image_not_in_environment_repository", rl.record, locks, "dev", ref("stg", D1),
                           {"git_commit": COMMIT, "signature_identity": IDENTITY}, NOW)
        tagged = ref("dev", D1).replace("@" + D1, ":1.0.0")
        self.assertRelease("image_ref_not_digest_pinned:" + tagged, rl.record, locks, "dev", tagged, None, NOW)
        self.assertEqual(locks, empty_locks())

    def test_dev_needs_source(self):
        self.assertRelease("dev:dev_source", rl.record, empty_locks(), "dev", ref("dev", D1),
                           {"git_commit": "main", "signature_identity": IDENTITY}, NOW)

    def test_history_keeps_previous_release_for_rollback(self):
        locks = empty_locks()
        locks["dev"] = rl.record(locks, "dev", ref("dev", D1), {"git_commit": COMMIT, "signature_identity": IDENTITY}, NOW)
        locks["dev"] = rl.record(locks, "dev", ref("dev", D2), {"git_commit": "b" * 40, "signature_identity": IDENTITY}, NOW)
        self.assertEqual(locks["dev"]["history"][0]["digest"], D1)
        self.assertEqual(locks["dev"]["history"][0]["source"], {"git_commit": COMMIT, "signature_identity": IDENTITY})
        # STG may still take the older DEV release (it is in history).
        locks["stg"] = rl.record(locks, "stg", ref("stg", D1, "111111111111"), now=NOW)
        self.assertEqual(rl.validate(locks), [])

    def test_only_a_valid_lock_releases_its_digests(self):
        """A history entry of another repository and the rest of a lock without a release open no promotion."""
        source = {"git_commit": COMMIT, "signature_identity": IDENTITY}
        locks = empty_locks()
        locks["dev"] = rl.record(locks, "dev", ref("dev", D1), source, NOW)
        other = {"purpose": ref("dev", D2).replace("synthetic-app", "dbt"),
                 "project": ref("dev", D2).replace("/demo-", "/other-"), "account": ref("dev", D2, "333333333333"),
                 "environment": ref("stg", D2),
                 "registry": "demo.jfrog.io/demo-dev-docker-local/synthetic-app@" + D2}
        for case, image in other.items():
            with self.subTest(case=case):
                bad = copy.deepcopy(locks)
                bad["dev"]["history"] = [{"ref": image, "digest": D2, "released_at": None, "source": source}]
                self.assertEqual(rl.validate(bad), ["dev:history_entry"])
                self.assertRelease("stg:digest_not_released_in_dev", rl.record, bad, "stg",
                                   ref("stg", D2, "111111111111"), now=NOW)
        for case, change in (("history", {"history": [rl.history_entry(locks["dev"])]}), ("source", {"source": source})):
            with self.subTest(case="unreleased " + case):
                left = empty_locks()
                left["dev"].update(change)
                self.assertEqual(rl.validate(left), ["dev:unreleased_lock_must_be_empty"])
                self.assertRelease("stg:digest_not_released_in_dev", rl.record, left, "stg",
                                   ref("stg", D1, "111111111111"), now=NOW)
        for broken in (None, "x", [None], [{"ref": 1}]):
            with self.subTest(broken=broken):
                bad = copy.deepcopy(locks)
                bad["dev"]["history"] = broken
                self.assertEqual(rl.validate(bad), ["dev:history_entry" if type(broken) is list else "dev:history"])

    def test_the_history_starts_again_in_another_registry(self):
        locks = empty_locks()
        source = {"git_commit": COMMIT, "signature_identity": IDENTITY}
        locks["dev"] = rl.record(locks, "dev", ref("dev", D1), source, NOW)
        moved = rl.record(locks, "dev", ref("dev", D2, DEV_ACCOUNT), source, NOW)
        self.assertEqual((moved["image"]["digest"], moved["history"]), (D2, []))

    def test_same_digest_twice_refused(self):
        locks = empty_locks()
        locks["dev"] = rl.record(locks, "dev", ref("dev", D1), {"git_commit": COMMIT, "signature_identity": IDENTITY}, NOW)
        before = copy.deepcopy(locks)
        self.assertRelease("already_released", rl.record, locks, "dev", ref("dev", D1),
                           {"git_commit": COMMIT, "signature_identity": IDENTITY}, NOW)
        self.assertEqual(locks, before)

    def test_tampered_lock_detected(self):
        locks = empty_locks()
        locks["dev"] = rl.record(locks, "dev", ref("dev", D1), {"git_commit": COMMIT, "signature_identity": IDENTITY}, NOW)
        locks["dev"]["image"]["digest"] = D2
        self.assertIn("dev:digest_mismatch", rl.validate(locks))


class Rendering(Guarded):
    def setUp(self):
        super().setUp()
        locks = empty_locks()
        self.lock = rl.record(locks, "dev", ref("dev", D1, DEV_ACCOUNT),
                              {"git_commit": COMMIT, "signature_identity": IDENTITY}, NOW)
        locks["dev"] = self.lock
        self.chain = chain_of(locks)

    def test_substitutions_configmap(self):
        """The pre-gate parts are compared separately; the public path stops at the current gate."""
        self.assertEqual(rl.configmap_name(self.lock, {"project": "demo"}), "demo-app-substitutions")
        self.assertEqual(self.lock["image"]["ref"], ref("dev", D1, DEV_ACCOUNT))
        self.assertEqual(rl.settings_for("dev", SETTINGS, False, reference=FLUX, expected_scope=DEV_SCOPE), SETTINGS)
        self.assertCode(CURRENT, rl.substitutions, self.lock, SETTINGS, False, reference=FLUX,
                        expected_scope=DEV_SCOPE, _chain=self.chain)
        # Argo CD has no substitutions ConfigMap: the Flux-only operation is refused at the comparison.
        self.assertCode("OPERATION_SELECTION_REFUSED", rl.substitutions, self.lock, SETTINGS, False,
                        reference=ARGO, expected_scope=DEV_SCOPE, _chain=self.chain)

    def test_missing_or_secret_like_settings_refused(self):
        self.assertRelease("settings_missing:vpc_cidr", rl.settings_for, "dev",
                           {k: v for k, v in SETTINGS.items() if k != "vpc_cidr"}, False)
        self.assertRelease("settings_value_refused:backend_hostname", rl.settings_for, "dev",
                           dict(SETTINGS, backend_hostname="password=hunter2"), False)
        self.assertRelease("settings_missing:db_host,db_name,db_user", rl.settings_for, "dev", SETTINGS, True)
        database = dict(SETTINGS, db_host="db.example.invalid", db_name="app", db_user="app")
        self.assertEqual(rl.settings_for("dev", database, True), database)
        vault = selection_reference({"secrets_management": "hashicorp_vault"},
                                    optional_changes={"vault_dynamic_credentials": True})
        dynamic = {k: v for k, v in database.items() if k not in ("app_secret_arn", "db_user")}
        self.assertEqual(rl.settings_for("dev", dynamic, True, reference=vault, expected_scope=DEV_SCOPE), dynamic)
        with self.assertRaises(rl.ReleaseError) as caught:
            rl.settings_for("dev", {k: v for k, v in dynamic.items() if k != "db_host"}, True,
                            reference=vault, expected_scope=DEV_SCOPE)
        self.assertEqual(str(caught.exception), "settings_missing:db_host")

    def test_unreleased_lock_refused(self):
        self.assertRelease("not_released", rl.substitutions, rl.empty("dev"), SETTINGS, False, reference=FLUX,
                           expected_scope=DEV_SCOPE)
        self.assertCode("KUSTOMIZE_REQUIRED", rl.substitutions, rl.empty("dev"), SETTINGS, False,
                        reference=selection_reference({"gitops": "flux_cd"}), expected_scope=DEV_SCOPE)
        self.assertCode("SECURITY_SCAN_REQUIRED", rl.substitutions, rl.empty("dev"), SETTINGS, False,
                        reference=selection_reference({"gitops": "flux_cd"}, {"kustomize": True, "trivy": False}),
                        expected_scope=DEV_SCOPE)
        self.assertCode("INVALID_SELECTION", rl.substitutions, rl.empty("stg"), SETTINGS, False)

    def test_substitute_keeps_comments_and_stops_on_unknown(self):
        self.assertEqual(rl.substitute("# ${var}\nimage: ${app_image}\n", {"app_image": "x"}), "# ${var}\nimage: x\n")
        self.assertRelease("unresolved_placeholder:unknown", rl.substitute, "name: ${unknown}\n", {})

    def test_render_overlay_tree(self):
        app = REPO / "kubernetes" / "apps" / "sample-api"
        self.assertEqual(rl.component_paths("sample-api", ARGO["selection"], False), SAMPLE_COMPONENTS)
        for part in ("base", *SAMPLE_COMPONENTS, "overlays/dev"):
            self.assertTrue((app / part).is_dir(), part)
        self.assertEqual(rl.check_paths("dev", ["kubernetes/apps/sample-api/releases/rendered/dev/base/deployment.yaml",
                                                "kubernetes/apps/sample-api/releases/rendered/dev/overlays/dev/kustomization.yaml"]),
                         [])
        with tempfile.TemporaryDirectory() as out:
            self.assertCode(CURRENT, rl.render, app, self.lock, SETTINGS, False, out, reference=ARGO,
                            expected_scope=DEV_SCOPE, _chain=self.chain)
            self.assertEqual(list(Path(out).iterdir()), [])

    def test_selected_settings_and_projection(self):
        vault = selection_reference({"secrets_management": "hashicorp_vault"}, {"kustomize": True})
        with self.subTest(case_id="REL-05.unselected_secret"):
            self.assertCode("UNSELECTED_SETTINGS", rl.settings_for, "dev", SETTINGS, False, reference=vault,
                            expected_scope=DEV_SCOPE)
            kept = {k: v for k, v in SETTINGS.items() if k != "app_secret_arn"}
            self.assertEqual(rl.settings_for("dev", kept, False, reference=vault, expected_scope=DEV_SCOPE), kept)
        with self.subTest(case_id="REL-05.image_setting"):
            self.assertCode("UNSELECTED_SETTINGS", rl.settings_for, "dev", dict(SETTINGS, app_image="x"), False,
                            reference=ARGO, expected_scope=DEV_SCOPE)
        with self.subTest(case_id="REL-05.scope"):
            self.assertCode("SETTINGS_SCOPE", rl.settings_for, "stg", SETTINGS, False, reference=ARGO,
                            expected_scope=DEV_SCOPE)
            self.assertCode("SETTINGS_SCOPE", rl.settings_for, "dev", dict(SETTINGS, project="other"), False,
                            reference=ARGO, expected_scope=DEV_SCOPE)
        with self.subTest(case_id="REL-05.dbt"):
            self.assertRelease("database_flag_not_supported_for_app", rl.settings_for, "dev",
                               ReleaseUnits.DBT_SETTINGS, True, "data-workloads")
            self.assertCode("SETTINGS_REGION", rl.settings_for, "dev",
                            dict(ReleaseUnits.DBT_SETTINGS, aws_region="us-east-1"), False, "data-workloads",
                            reference=FLUX, expected_scope=DEV_SCOPE)
            self.assertEqual(rl.settings_for("dev", ReleaseUnits.DBT_SETTINGS, False, "data-workloads",
                                             reference=FLUX, expected_scope=DEV_SCOPE), ReleaseUnits.DBT_SETTINGS)
        with self.subTest(case_id="REL-05.components"):
            dynamic = selection_reference({"secrets_management": "hashicorp_vault"},
                                          optional_changes={"vault_dynamic_credentials": True})["selection"]
            amp = selection_reference({"metrics_storage": "amazon_managed_prometheus"},
                                      {"prometheus_collector": False})["selection"]
            self.assertEqual(rl.component_paths("sample-api", vault["selection"], False),
                             ["components/secrets-vault", "components/metrics", "components/tracing"])
            self.assertEqual(rl.component_paths("sample-api", ARGO["selection"], True),
                             SAMPLE_COMPONENTS + ["components/database-iam"])
            self.assertEqual(rl.component_paths("sample-api", dynamic, True),
                             ["components/secrets-vault", "components/metrics", "components/tracing",
                              "components/database-vault"])
            self.assertEqual(rl.component_paths("sample-api", amp, False),
                             ["components/secrets-aws", "components/tracing"])
            self.assertEqual(rl.component_paths("data-workloads", FLUX["selection"], False), [])
            self.assertCode("DATABASE_CONTEXT", rl.component_paths, "data-workloads", FLUX["selection"], True)
            self.assertCode("DATABASE_CONTEXT", rl.component_paths, "sample-api", ARGO["selection"], "false")
        with self.subTest(case_id="REL-05.projection"):
            sample = rl.project_application("sample-api", reference=ARGO, expected_scope=DEV_SCOPE, settings=SETTINGS)
            self.assertEqual((sample["app"], sample["purpose"], sample["components"], sample["path"],
                              sample["substitutions_path"], sample["sources"], sample["status"],
                              sample["activation_permitted"]),
                             ("sample-api", "synthetic-app", SAMPLE_COMPONENTS,
                              "kubernetes/apps/sample-api/releases/rendered/dev/overlays/dev", None,
                              ["base", *SAMPLE_COMPONENTS, "overlays/dev"], "BLOCKED", False))
            self.assertNotIn("SETTINGS_REQUIRED", sample["blockers"])
            flux = rl.project_application("sample-api", reference=FLUX, expected_scope=DEV_SCOPE)
            self.assertEqual(flux["substitutions_path"], "kubernetes/apps/sample-api/releases/generated/dev")
            self.assertIn("SETTINGS_REQUIRED", flux["blockers"])
            data = rl.project_application("data-workloads", reference=FLUX, expected_scope=DEV_SCOPE,
                                          settings=ReleaseUnits.DBT_SETTINGS)
            self.assertEqual((data["purpose"], data["components"], data["path"], data["substitutions_path"],
                              data["sources"]),
                             ("dbt", [], "kubernetes/apps/data-workloads/releases/rendered/dev",
                              "kubernetes/apps/data-workloads/releases/generated/dev", ["dbt-cronjob.template.yaml"]))
            plain = rl.project_application("sample-api", reference=selection_reference(), expected_scope=DEV_SCOPE,
                                           settings=SETTINGS)
            self.assertTrue({"KUSTOMIZE_REQUIRED", "O05_PENDING"} <= set(plain["blockers"]))
        with self.subTest(case_id="REL-05.apm"):
            self.assertRelease("apm_trusted_handoff_not_implemented", rl.require_apm_materialization,
                               ARGO["selection"], project="demo", environment="dev", gitops="eks_argocd_capability")
            self.assertRelease("apm_selection_required", rl.require_apm_materialization, None, project="demo",
                               environment="dev", gitops="eks_argocd_capability")


class RollbackAndPaths(Checks):
    def test_prod_older_than_previous_is_refused(self):
        middle = "sha256:" + "3" * 64
        current = {"image": {"digest": D2},
                   "history": [{"digest": middle}, {"digest": D1}]}
        self.assertRelease("rollback_not_immediately_previous", rl.rollback,
                           {"prod": current}, "prod", D1, NOW)

    """Pass 10 (written, not run): rollback only to approved history; release writer path allowlist."""

    def released_twice(self):
        locks = empty_locks()
        locks["dev"] = rl.record(locks, "dev", ref("dev", D1), {"git_commit": COMMIT, "signature_identity": IDENTITY}, NOW)
        locks["dev"] = rl.record(locks, "dev", ref("dev", D2), {"git_commit": "b" * 40, "signature_identity": IDENTITY}, NOW)
        return locks

    def test_dev_rollback_restores_digest_and_source(self):
        locks = self.released_twice()
        before = copy.deepcopy(locks)
        back = rl.rollback(locks, "dev", D1, NOW)
        self.assertEqual(locks, before)
        self.assertEqual(back["image"]["digest"], D1)
        self.assertEqual(back["source"]["git_commit"], COMMIT)
        self.assertEqual(back["history"][0]["digest"], D2)
        locks["dev"] = back
        self.assertEqual(rl.validate(locks), [])
        missing = self.released_twice()
        del missing["dev"]["history"][0]["source"]
        self.assertRelease("rollback_source_unknown", rl.rollback, missing, "dev", D1, NOW)

    def test_rollback_refuses_unknown_digest(self):
        self.assertRelease("rollback_target_not_in_history", rl.rollback, self.released_twice(), "dev",
                           "sha256:" + "3" * 64, NOW)

    def test_rollback_refuses_current_digest(self):
        self.assertRelease("already_released", rl.rollback, self.released_twice(), "dev", D2, NOW)

    def test_stg_rollback_needs_lower_release(self):
        locks = self.released_twice()
        locks["stg"] = rl.record(locks, "stg", ref("stg", D1, "111111111111"), now=NOW)
        locks["stg"] = rl.record(locks, "stg", ref("stg", D2, "111111111111"), now=NOW)
        back = rl.rollback(locks, "stg", D1, NOW)
        self.assertEqual(back["promoted_from"], {"environment": "dev", "digest": D1})
        # STG keeps D1 in its history, but DEV no longer lists it: the rollback is refused.
        locks["dev"]["history"] = [item for item in locks["dev"]["history"] if item["digest"] != D1]
        self.assertRelease("stg:digest_not_released_in_dev", rl.rollback, locks, "stg", D1, NOW)

    def test_check_paths(self):
        ok = ["kubernetes/apps/sample-api/releases/stg.json",
              "kubernetes/apps/sample-api/releases/rendered/stg/overlays/stg/kustomization.yaml"]
        self.assertEqual(rl.check_paths("stg", ok), [])
        bad = ["kubernetes/apps/sample-api/releases/prod.json", ".github/workflows/x.yml",
               "kubernetes/apps/sample-api/releases/rendered/stg/../prod/a.yaml",
               "kubernetes/apps/sample-api/releases/rendered/stg/notes.txt",
               "kubernetes/apps/data-workloads/releases/stg.json",
               "/kubernetes/apps/sample-api/releases/stg.json",
               "kubernetes/apps/sample-api/releases//stg.json"]
        self.assertEqual(rl.check_paths("stg", bad), sorted(bad))
        self.assertRelease("environment", rl.check_paths, "qa", ok)


class ReleaseUnits(Guarded):
    """Pass 11 (written, not run): per-application locks (cicd/promotion/apps.json)."""

    DBT = "data-workloads"
    DBT_SETTINGS = {"project": "demo", "environment": "dev", "aws_region": "ca-central-1",
                    "vpc_cidr": "10.0.0.0/16", "redshift_workgroup_endpoint": "wg.example.invalid",
                    "redshift_database": "warehouse", "dbt_schema": "analytics", "dbt_schedule": "30 3 * * *",
                    "warehouse_input_database": "warehouse", "warehouse_input_schema": "approved",
                    "warehouse_input_table": "events", "warehouse_projection_columns": '["event_id","observed_at"]'}

    def dbt_ref(self, environment, digest, account="000000000000", project="project"):
        return "{}.dkr.ecr.ca-central-1.amazonaws.com/{}-{}-ecr-dbt@{}".format(account, project, environment, digest)

    def dbt_locks(self):
        return {e: rl.empty(e, app=self.DBT) for e in rl.ENVIRONMENTS}

    def test_committed_dbt_locks_are_valid(self):
        lock_dir = REPO / "kubernetes" / "apps" / "data-workloads" / "releases"
        self.assertEqual(rl.validate(rl.load_locks(lock_dir), self.DBT), [])

    def test_dbt_chain_and_purpose_isolation(self):
        locks = self.dbt_locks()
        locks["dev"] = rl.record(locks, "dev", self.dbt_ref("dev", D1),
                                 {"git_commit": COMMIT, "signature_identity": IDENTITY}, NOW, app=self.DBT)
        self.assertEqual(locks["dev"]["schema"], "data-workloads-release/v1")
        self.assertEqual(locks["dev"]["purpose"], "dbt")
        locks["stg"] = rl.record(locks, "stg", self.dbt_ref("stg", D1, "111111111111"), now=NOW, app=self.DBT)
        self.assertEqual(rl.validate(locks, self.DBT), [])
        self.assertRelease("image_purpose_not_this_application:synthetic-app", rl.record, self.dbt_locks(), "dev",
                           ref("dev", D1), {"git_commit": COMMIT, "signature_identity": IDENTITY}, NOW, app=self.DBT)
        self.assertRelease("image_purpose_not_this_application:dbt", rl.record, empty_locks(), "dev",
                           self.dbt_ref("dev", D1), {"git_commit": COMMIT, "signature_identity": IDENTITY}, NOW)

    def test_dbt_substitutions_and_templates(self):
        locks = self.dbt_locks()
        lock = rl.record(locks, "dev", self.dbt_ref("dev", D1, DEV_ACCOUNT, "demo"),
                         {"git_commit": COMMIT, "signature_identity": IDENTITY}, NOW, app=self.DBT)
        locks["dev"] = lock
        chain = chain_of(locks)
        context = dict(reference=FLUX, expected_scope=DEV_SCOPE, _chain=chain)
        self.assertEqual(rl.configmap_name(lock, {"project": "demo"}), "demo-data-substitutions")
        self.assertCode(CURRENT, rl.substitutions, lock, self.DBT_SETTINGS, False, **context)
        self.assertCode("UNSELECTED_SETTINGS", rl.settings_for, "dev", dict(self.DBT_SETTINGS, dbt_image="x"), False,
                        self.DBT, reference=FLUX, expected_scope=DEV_SCOPE)
        self.assertRelease("image_comes_from_the_lock_only", rl.settings_for, "dev",
                           dict(self.DBT_SETTINGS, dbt_image="x"), False, self.DBT)
        self.assertRelease("settings_environment_mismatch", rl.settings_for, "dev",
                           dict(self.DBT_SETTINGS, environment="prod"), False, self.DBT)
        app_dir = REPO / "kubernetes" / "apps" / "data-workloads"
        # The template pair after an authorized render is dbt-cronjob.yaml + kustomization.yaml (Batch 12B).
        with tempfile.TemporaryDirectory() as out:
            self.assertCode(CURRENT, rl.render, app_dir, lock, self.DBT_SETTINGS, False, out, **context)
            self.assertEqual(list(Path(out).iterdir()), [])
        with tempfile.TemporaryDirectory() as out:
            self.assertCode(CURRENT, rl.generate, lock, self.DBT_SETTINGS, False, out, **context)
            self.assertEqual(list(Path(out).iterdir()), [])

    def test_the_dbt_job_passes_the_variables_of_its_models(self):
        app_dir = REPO / "kubernetes" / "apps" / "data-workloads"
        text = rl.substitute((app_dir / "dbt-cronjob.template.yaml").read_text(encoding="utf-8"),
                             dict(self.DBT_SETTINGS, dbt_image="image"))
        given = json.loads(re.search(r"- --vars\n +- '([^'\n]+)'\n", text)[1])
        self.assertEqual(given, {"warehouse_input_database": "warehouse", "warehouse_input_schema": "approved",
                                 "warehouse_input_table": "events",
                                 "warehouse_projection_columns": ["event_id", "observed_at"]})
        models = "".join(path.read_text(encoding="utf-8") for path in sorted((REPO / "data/dbt/models").iterdir()))
        self.assertEqual(set(re.findall(r"var\('([a-z_]+)'\)", models)), set(given))
        example = json.loads((app_dir / "releases/settings.example.json").read_text(encoding="utf-8"))
        self.assertEqual(rl.settings_for("dev", example, False, self.DBT), example)
        for key in given:
            missing = {name: value for name, value in self.DBT_SETTINGS.items() if name != key}
            self.assertRelease("settings_missing:" + key, rl.settings_for, "dev", missing, False, self.DBT)
        columns = "warehouse_projection_columns"
        for key, value in (("warehouse_input_database", "Warehouse"), ("warehouse_input_schema", 'a", "b'),
                           ("warehouse_input_table", "a.b"), ("warehouse_input_table", "a" * 64), (columns, "event_id"),
                           (columns, "[]"), (columns, '{"a":1}'), (columns, "[1]"), (columns, '["*"]'),
                           (columns, '["a","a"]'), (columns, '["a", "b"]'), (columns, '["\\u0061"]')):
            with self.subTest(key=key, value=value):
                self.assertRelease("invalid_dbt_projection", rl.settings_for, "dev",
                                   dict(self.DBT_SETTINGS, **{key: value}), False, self.DBT)

    def test_check_paths_per_app(self):
        base = "kubernetes/apps/data-workloads/releases/"
        ok = [base + "dev.json", base + "rendered/dev/dbt-cronjob.yaml", base + "generated/dev/substitutions.yaml"]
        self.assertEqual(rl.check_paths("dev", ok, app=self.DBT), [])
        bad = ["kubernetes/apps/sample-api/releases/dev.json", base + "generated/stg/substitutions.yaml"]
        self.assertEqual(rl.check_paths("dev", bad, app=self.DBT), sorted(bad))
        self.assertRelease("lock_dir_not_this_application:kubernetes/apps/sample-api/releases", rl.check_paths,
                           "dev", ok, "kubernetes/apps/sample-api/releases", app=self.DBT)


class GuardedRelease(Guarded):
    """Batch 12A REL-05/08/09/10 (A02 part): release inputs and refusal before any write."""

    def released(self):
        locks = empty_locks()
        locks["dev"] = rl.record(locks, "dev", ref("dev", D1, DEV_ACCOUNT),
                                 {"git_commit": COMMIT, "signature_identity": IDENTITY}, NOW)
        return locks

    def test_candidate_and_inputs(self):
        locks = self.released()
        lock = locks["dev"]
        chain = chain_of(locks)
        expected = {"registry": "ecr", "gitops": "eks_argocd_capability", "artifactory_host": None,
                    "image_ref": ref("dev", D1, DEV_ACCOUNT), "artifact_digest": D1,
                    "lock_raw_sha256": chain[1]["dev"], "lock_object_sha256": HC(lock),
                    "proposed_lock_object_sha256": None, "chain_sha256": HC(chain[1]),
                    "rendered_inventory_sha256": None, "generated_inventory_sha256": None, "database": False,
                    "settings_sha256": HC(SETTINGS), "route_context_sha256": None, "route_contract_sha256": None,
                    "build_source_commit": COMMIT, "signature_identity": IDENTITY}
        with self.subTest(case_id="REL-08.inputs"):
            self.assertEqual(rl._release_inputs(lock, SETTINGS, False, reference=ARGO, expected_scope=DEV_SCOPE,
                                                chain=chain), expected)
        with self.subTest(case_id="REL-08.pretty_raw"):
            pretty = chain_of(locks, pretty=("dev",))
            self.assertNotEqual(pretty[1]["dev"], chain[1]["dev"])
            result = rl._release_inputs(lock, SETTINGS, False, reference=ARGO, expected_scope=DEV_SCOPE, chain=pretty)
            self.assertEqual(result, dict(expected, lock_raw_sha256=pretty[1]["dev"], chain_sha256=HC(pretty[1])))
        with self.subTest(case_id="REL-08.lock_generation"):
            caller = copy.deepcopy(lock)
            caller["image"]["released_at"] = "2026-12-12T00:00:01Z"
            self.assertCode("LOCK_GENERATION", rl._release_inputs, caller, SETTINGS, False, reference=ARGO,
                            expected_scope=DEV_SCOPE, chain=chain)
        with self.subTest(case_id="REL-09.release_required"):
            empty = empty_locks()
            self.assertCode("RELEASE_REQUIRED", rl._release_inputs, empty["dev"], SETTINGS, False, reference=ARGO,
                            expected_scope=DEV_SCOPE, chain=chain_of(empty))
        with self.subTest(case_id="REL-08.record_proposal"):
            source = {"git_commit": "b" * 40, "signature_identity": IDENTITY}
            proposed = rl.record(locks, "dev", ref("dev", D2, DEV_ACCOUNT), source, NOW)
            self.assertEqual(rl._release_inputs(lock, None, False, reference=ARGO, expected_scope=DEV_SCOPE,
                                                proposed=proposed, chain=chain),
                             dict(expected, image_ref=ref("dev", D2, DEV_ACCOUNT), artifact_digest=D2,
                                  proposed_lock_object_sha256=HC(proposed), settings_sha256=None,
                                  build_source_commit="b" * 40))
            self.assertCode("SETTINGS_REQUIRED", rl._release_inputs, lock, None, False, reference=ARGO,
                            expected_scope=DEV_SCOPE, chain=chain)
        with self.subTest(case_id="REL-10.output_path"):
            with tempfile.TemporaryDirectory() as out:
                self.assertCode("OUTPUT_PATH_REFUSED", rl.require_output, lock, str(Path(out).resolve()), "rendered")
                self.assertEqual(list(Path(out).iterdir()), [])
        with self.subTest(case_id="REL-10.candidate_preview"):
            before = copy.deepcopy(locks)
            new = rl.candidate_change(locks, "record", app="sample-api", reference=ARGO, expected_scope=DEV_SCOPE,
                                      image_ref=ref("dev", D2, DEV_ACCOUNT),
                                      source={"git_commit": "b" * 40, "signature_identity": IDENTITY})
            self.assertEqual(locks, before)
            self.assertEqual((new["status"], new["image"]["digest"], new["history"][0]["digest"]), ("RELEASED", D2, D1))
            self.assertCode("APPLICATION_REFERENCE_MISMATCH", rl.candidate_change, locks, "record", app="sample-api",
                            reference=ARGO, expected_scope=DEV_SCOPE, image_ref=ref("dev", D2),
                            source={"git_commit": "b" * 40, "signature_identity": IDENTITY})
            self.assertCode("INVALID_ACTION", rl.candidate_change, locks, "delete", app="sample-api", reference=ARGO,
                            expected_scope=DEV_SCOPE)
            self.assertEqual(locks, before)

    def test_refuses_before_write(self):
        for app in ("sample-api", "data-workloads"):
            with self.subTest(case_id="REL-09.committed." + app):
                path = REPO / "kubernetes" / "apps" / app / "releases" / "dev.json"
                raw = path.read_bytes()
                self.assertEqual(hashlib.sha1(b"blob %d\0" % len(raw) + raw).hexdigest(), COMMITTED_BLOBS[app])
                lock = json.loads(raw)
                self.assertEqual((lock["status"], lock["image"]), ("NOT_RELEASED", None))
                settings = SETTINGS if app == "sample-api" else ReleaseUnits.DBT_SETTINGS
                reference = ARGO if app == "sample-api" else FLUX
                self.assertCode("RELEASE_REQUIRED", rl._release_inputs, lock, settings, False, reference=reference,
                                expected_scope=DEV_SCOPE)
                self.assertRelease("nothing_to_roll_back", rl.candidate_change, rl.load_locks(path.parent), "rollback",
                                   app=app, reference=reference, expected_scope=DEV_SCOPE, digest=D1)
                with tempfile.TemporaryDirectory() as out:
                    self.assertRelease("not_released", rl.render, REPO / "kubernetes" / "apps" / app, lock, settings,
                                       False, out, reference=reference, expected_scope=DEV_SCOPE)
                    self.assertEqual(list(Path(out).iterdir()), [])
                self.assertEqual(path.read_bytes(), raw)


if __name__ == "__main__":
    unittest.main()
