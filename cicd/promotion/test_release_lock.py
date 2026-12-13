"""Offline tests for release_lock.py (pre-implementation pass 8: written, not run)."""
import datetime
import tempfile
import unittest
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import release_lock as rl  # noqa: E402

D1 = "sha256:" + "1" * 64
D2 = "sha256:" + "2" * 64
COMMIT = "a" * 40
IDENTITY = "https://github.com/owner/repo/.github/workflows/image-supply-chain.yml@refs/heads/main"
NOW = datetime.datetime(2026, 12, 12, tzinfo=datetime.timezone.utc)


def ref(environment, digest, account="000000000000"):
    return "{}.dkr.ecr.ca-central-1.amazonaws.com/demo-{}-ecr-synthetic-app@{}".format(account, environment, digest)


SETTINGS = {"project": "demo", "vpc_cidr": "10.0.0.0/16", "backend_hostname": "api.example.invalid",
            "trust_domain": "cluster.local", "prometheus_release": "kps", "prometheus_namespace": "monitoring",
            "app_secret_arn": "arn:aws:secretsmanager:ca-central-1:000000000000:secret:/demo/app-AbCdEf"}


def empty_locks():
    return {e: rl.empty(e) for e in rl.ENVIRONMENTS}


class ReleaseChain(unittest.TestCase):
    def test_empty_locks_are_valid(self):
        self.assertEqual(rl.validate(empty_locks()), [])

    def test_dev_stg_prod_chain(self):
        locks = empty_locks()
        locks["dev"] = rl.record(locks, "dev", ref("dev", D1), {"git_commit": COMMIT, "signature_identity": IDENTITY}, NOW)
        locks["stg"] = rl.record(locks, "stg", ref("stg", D1, "111111111111"), now=NOW)
        locks["prod"] = rl.record(locks, "prod", ref("prod", D1, "222222222222"), now=NOW)
        self.assertEqual(rl.validate(locks), [])
        self.assertEqual(locks["prod"]["promoted_from"], {"environment": "stg", "digest": D1})

    def test_stg_refuses_unreleased_digest(self):
        locks = empty_locks()
        locks["dev"] = rl.record(locks, "dev", ref("dev", D1), {"git_commit": COMMIT, "signature_identity": IDENTITY}, NOW)
        with self.assertRaises(rl.ReleaseError):
            rl.record(locks, "stg", ref("stg", D2, "111111111111"), now=NOW)

    def test_prod_cannot_skip_stg(self):
        locks = empty_locks()
        locks["dev"] = rl.record(locks, "dev", ref("dev", D1), {"git_commit": COMMIT, "signature_identity": IDENTITY}, NOW)
        with self.assertRaises(rl.ReleaseError):
            rl.record(locks, "prod", ref("prod", D1, "222222222222"), now=NOW)

    def test_wrong_repository_and_tag_refused(self):
        locks = empty_locks()
        with self.assertRaises(rl.ReleaseError):
            rl.record(locks, "dev", ref("stg", D1), {"git_commit": COMMIT, "signature_identity": IDENTITY}, NOW)
        with self.assertRaises(rl.ReleaseError):
            rl.record(locks, "dev", ref("dev", D1).replace("@" + D1, ":1.0.0"), None, NOW)

    def test_dev_needs_source(self):
        with self.assertRaises(rl.ReleaseError):
            rl.record(empty_locks(), "dev", ref("dev", D1), {"git_commit": "main", "signature_identity": IDENTITY}, NOW)

    def test_history_keeps_previous_release_for_rollback(self):
        locks = empty_locks()
        locks["dev"] = rl.record(locks, "dev", ref("dev", D1), {"git_commit": COMMIT, "signature_identity": IDENTITY}, NOW)
        locks["dev"] = rl.record(locks, "dev", ref("dev", D2), {"git_commit": "b" * 40, "signature_identity": IDENTITY}, NOW)
        self.assertEqual(locks["dev"]["history"][0]["digest"], D1)
        # STG may still take the older DEV release (it is in history).
        locks["stg"] = rl.record(locks, "stg", ref("stg", D1, "111111111111"), now=NOW)
        self.assertEqual(rl.validate(locks), [])

    def test_same_digest_twice_refused(self):
        locks = empty_locks()
        locks["dev"] = rl.record(locks, "dev", ref("dev", D1), {"git_commit": COMMIT, "signature_identity": IDENTITY}, NOW)
        with self.assertRaises(rl.ReleaseError):
            rl.record(locks, "dev", ref("dev", D1), {"git_commit": COMMIT, "signature_identity": IDENTITY}, NOW)

    def test_tampered_lock_detected(self):
        locks = empty_locks()
        locks["dev"] = rl.record(locks, "dev", ref("dev", D1), {"git_commit": COMMIT, "signature_identity": IDENTITY}, NOW)
        locks["dev"]["image"]["digest"] = D2
        self.assertIn("dev:digest_mismatch", rl.validate(locks))


class Rendering(unittest.TestCase):
    def setUp(self):
        locks = empty_locks()
        self.lock = rl.record(locks, "dev", ref("dev", D1), {"git_commit": COMMIT, "signature_identity": IDENTITY}, NOW)

    def test_substitutions_configmap(self):
        text = rl.substitutions(self.lock, SETTINGS, False)
        self.assertIn('name: "demo-app-substitutions"', text)
        self.assertIn('app_image: "' + ref("dev", D1) + '"', text)

    def test_missing_or_secret_like_settings_refused(self):
        with self.assertRaises(rl.ReleaseError):
            rl.substitutions(self.lock, {k: v for k, v in SETTINGS.items() if k != "vpc_cidr"}, False)
        with self.assertRaises(rl.ReleaseError):
            rl.substitutions(self.lock, dict(SETTINGS, backend_hostname="password=hunter2"), False)
        with self.assertRaises(rl.ReleaseError):
            rl.substitutions(self.lock, SETTINGS, True)  # database settings missing

    def test_unreleased_lock_refused(self):
        with self.assertRaises(rl.ReleaseError):
            rl.substitutions(rl.empty("stg"), SETTINGS, False)

    def test_substitute_keeps_comments_and_stops_on_unknown(self):
        self.assertEqual(rl.substitute("# ${var}\nimage: ${app_image}\n", {"app_image": "x"}), "# ${var}\nimage: x\n")
        with self.assertRaises(rl.ReleaseError):
            rl.substitute("name: ${unknown}\n", {})

    def test_render_overlay_tree(self):
        app = Path(__file__).resolve().parents[2] / "kubernetes" / "apps" / "sample-api"
        with tempfile.TemporaryDirectory() as out:
            written = rl.render(app, self.lock, SETTINGS, False, out)
            self.assertIn("overlays/dev/kustomization.yaml", written)
            self.assertIn("base/deployment.yaml", written)
            self.assertNotIn("${app_image}", (Path(out) / "base" / "deployment.yaml").read_text())



class RollbackAndPaths(unittest.TestCase):
    """Pass 10 (written, not run): rollback only to approved history; release writer path allowlist."""

    def released_twice(self):
        locks = empty_locks()
        locks["dev"] = rl.record(locks, "dev", ref("dev", D1), {"git_commit": COMMIT, "signature_identity": IDENTITY}, NOW)
        locks["dev"] = rl.record(locks, "dev", ref("dev", D2), {"git_commit": "b" * 40, "signature_identity": IDENTITY}, NOW)
        return locks

    def test_dev_rollback_restores_digest_and_source(self):
        locks = self.released_twice()
        back = rl.rollback(locks, "dev", D1, NOW)
        self.assertEqual(back["image"]["digest"], D1)
        self.assertEqual(back["source"]["git_commit"], COMMIT)
        self.assertEqual(back["history"][0]["digest"], D2)
        locks["dev"] = back
        self.assertEqual(rl.validate(locks), [])

    def test_rollback_refuses_unknown_digest(self):
        with self.assertRaises(rl.ReleaseError):
            rl.rollback(self.released_twice(), "dev", "sha256:" + "3" * 64, NOW)

    def test_rollback_refuses_current_digest(self):
        with self.assertRaises(rl.ReleaseError):
            rl.rollback(self.released_twice(), "dev", D2, NOW)

    def test_stg_rollback_needs_lower_release(self):
        locks = self.released_twice()
        locks["stg"] = rl.record(locks, "stg", ref("stg", D1, "111111111111"), now=NOW)
        locks["stg"] = rl.record(locks, "stg", ref("stg", D2, "111111111111"), now=NOW)
        back = rl.rollback(locks, "stg", D1, NOW)
        self.assertEqual(back["promoted_from"], {"environment": "dev", "digest": D1})

    def test_check_paths(self):
        ok = ["kubernetes/apps/sample-api/releases/stg.json",
              "kubernetes/apps/sample-api/releases/rendered/stg/overlays/stg/kustomization.yaml"]
        self.assertEqual(rl.check_paths("stg", ok), [])
        bad = ["kubernetes/apps/sample-api/releases/prod.json", ".github/workflows/x.yml",
               "kubernetes/apps/sample-api/releases/rendered/stg/../prod/a.yaml",
               "kubernetes/apps/sample-api/releases/rendered/stg/notes.txt"]
        self.assertEqual(rl.check_paths("stg", bad), sorted(bad))

class ReleaseUnits(unittest.TestCase):
    """Pass 11 (written, not run): per-application locks (cicd/promotion/apps.json)."""

    DBT = "data-workloads"
    DBT_SETTINGS = {"project": "project", "environment": "dev", "aws_region": "ca-central-1",
                    "vpc_cidr": "10.0.0.0/16", "redshift_workgroup_endpoint": "wg.example.invalid",
                    "redshift_database": "warehouse", "dbt_schema": "analytics", "dbt_schedule": "30 3 * * *"}

    def dbt_ref(self, environment, digest, account="000000000000"):
        return "{}.dkr.ecr.ca-central-1.amazonaws.com/project-{}-ecr-dbt@{}".format(account, environment, digest)

    def dbt_locks(self):
        return {e: rl.empty(e, app=self.DBT) for e in rl.ENVIRONMENTS}

    def test_committed_dbt_locks_are_valid(self):
        lock_dir = Path(__file__).resolve().parents[2] / "kubernetes" / "apps" / "data-workloads" / "releases"
        self.assertEqual(rl.validate(rl.load_locks(lock_dir), self.DBT), [])

    def test_dbt_chain_and_purpose_isolation(self):
        locks = self.dbt_locks()
        locks["dev"] = rl.record(locks, "dev", self.dbt_ref("dev", D1),
                                 {"git_commit": COMMIT, "signature_identity": IDENTITY}, NOW, app=self.DBT)
        self.assertEqual(locks["dev"]["schema"], "data-workloads-release/v1")
        locks["stg"] = rl.record(locks, "stg", self.dbt_ref("stg", D1, "111111111111"), now=NOW, app=self.DBT)
        self.assertEqual(rl.validate(locks, self.DBT), [])
        with self.assertRaises(rl.ReleaseError):
            rl.record(self.dbt_locks(), "dev", ref("dev", D1),
                      {"git_commit": COMMIT, "signature_identity": IDENTITY}, NOW, app=self.DBT)
        with self.assertRaises(rl.ReleaseError):
            rl.record(empty_locks(), "dev", self.dbt_ref("dev", D1),
                      {"git_commit": COMMIT, "signature_identity": IDENTITY}, NOW)

    def test_dbt_substitutions_and_templates(self):
        locks = self.dbt_locks()
        lock = rl.record(locks, "dev", self.dbt_ref("dev", D1),
                         {"git_commit": COMMIT, "signature_identity": IDENTITY}, NOW, app=self.DBT)
        text = rl.substitutions(lock, self.DBT_SETTINGS, False)
        self.assertIn('name: "project-data-substitutions"', text)
        self.assertIn("dbt_image", text)
        with self.assertRaises(rl.ReleaseError):
            rl.substitutions(lock, dict(self.DBT_SETTINGS, dbt_image="x"), False)
        with self.assertRaises(rl.ReleaseError):
            rl.substitutions(lock, dict(self.DBT_SETTINGS, environment="prod"), False)
        app_dir = Path(__file__).resolve().parents[2] / "kubernetes" / "apps" / "data-workloads"
        with tempfile.TemporaryDirectory() as out:
            self.assertEqual(rl.render(app_dir, lock, self.DBT_SETTINGS, False, out), ["dbt-cronjob.yaml"])
            self.assertNotIn("${dbt_image}", (Path(out) / "dbt-cronjob.yaml").read_text())
        with tempfile.TemporaryDirectory() as out:
            self.assertEqual(rl.generate(lock, self.DBT_SETTINGS, False, out), ["kustomization.yaml", "substitutions.yaml"])

    def test_check_paths_per_app(self):
        base = "kubernetes/apps/data-workloads/releases/"
        ok = [base + "dev.json", base + "rendered/dev/dbt-cronjob.yaml", base + "generated/dev/substitutions.yaml"]
        self.assertEqual(rl.check_paths("dev", ok, app=self.DBT), [])
        bad = ["kubernetes/apps/sample-api/releases/dev.json", base + "generated/stg/substitutions.yaml"]
        self.assertEqual(rl.check_paths("dev", bad, app=self.DBT), sorted(bad))
        with self.assertRaises(rl.ReleaseError):
            rl.check_paths("dev", ok, "kubernetes/apps/sample-api/releases", app=self.DBT)


if __name__ == "__main__":
    unittest.main()
