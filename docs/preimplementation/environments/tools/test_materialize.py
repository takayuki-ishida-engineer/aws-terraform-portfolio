"""Offline tests for materialize.py (candidate; not registered in CI, not run here).

Run: python3 -I -m unittest discover -s docs/preimplementation/environments/tools -p 'test_*.py'
"""
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import materialize  # noqa: E402


class MaterializeTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.model = materialize.load_model()
        cls.tmp = tempfile.TemporaryDirectory()
        cls.out = Path(cls.tmp.name) / "stg"
        cls.manifest = materialize.materialize("stg", cls.out, model=cls.model)
        cls.root = cls.out / "infra" / "services" / "stg" / "ca-central-1"

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_every_root_in_apply_order(self):
        self.assertEqual(list(self.manifest["roots"]), self.model["apply_order"])
        self.assertEqual(len(set(self.model["apply_order"])), len(self.model["apply_order"]))

    def test_catalog_roots_are_all_listed(self):
        catalog = json.loads((materialize.REPO / self.model["catalog"]).read_text())
        ids = {r["root_id"] for r in catalog["roots"]}
        self.assertLessEqual(ids, set(self.model["apply_order"]))
        self.assertEqual(set(self.model["apply_order"]) - ids, set(self.model["branch_roots"]))

    def test_backend_is_s3_with_catalog_key(self):
        for root in self.model["apply_order"]:
            backend = (self.root / root / "backend.tf").read_text()
            self.assertIn('backend "s3" {}', backend, root)
            if root == "tfstate":
                self.assertFalse((self.root / root / "backend.s3.tfbackend.example").exists())
                continue
            settings = (self.root / root / "backend.s3.tfbackend.example").read_text()
            self.assertIn(f'key          = "project/stg/ca-central-1/{root}/terraform.tfstate"', settings)
            self.assertIn('bucket       = "project-stg-s3-tfstate"', settings)
            self.assertIn("use_lockfile = true", settings)
            self.assertIn("kms_key_id   = \"<stg-state-kms-key-arn>\"", settings)
            self.assertNotRegex(settings, r"(?im)^(profile|role_arn|access_key|secret_key|token)\s*=")

    def test_scope_bindings_rewritten(self):
        for root in self.model["apply_order"]:
            for path in (self.root / root).rglob("*"):
                if path.suffix in (".tf", ".json", ".tfvars") and path.name != "MANIFEST.json":
                    text = path.read_text()
                    self.assertNotIn('var.scope.environment == \\"dev\\"', text, path)
                    self.assertNotRegex(text, r'(?m)^\s*environment\s*=\s*"dev"', path)

    def test_network_is_two_az(self):
        tfvars = (self.root / "network" / "terraform.tfvars").read_text()
        self.assertIn('vpc_cidr = "10.41.0.0/16"', tfvars)
        self.assertIn('"ca-central-1b" = "public2"', tfvars)
        variables = (self.root / "network" / "variables.tf").read_text()
        self.assertIn("STG requires one public NAT in every private subnet AZ", variables)

    def test_dev_loopback_refused(self):
        self.assertIn('"stg" == "dev"', (self.root / "api" / "variables.tf").read_text())

    def test_untracked_and_test_files_not_copied(self):
        for root in self.model["apply_order"]:
            self.assertFalse((self.root / root / "tests").exists(), root)
            self.assertFalse((self.root / root / "local.auto.tfvars").exists(), root)

    def test_refuses_repository_output(self):
        with self.assertRaises(SystemExit):
            materialize.materialize("prod", materialize.REPO / "build" / "x", model=self.model)

    def test_refuses_source_environment(self):
        with self.assertRaises(SystemExit):
            materialize.materialize("dev", Path(self.tmp.name) / "dev", model=self.model)

    def test_registry_lock_is_generated_for_the_environment(self):
        registry = self.root / "registry"
        lock = json.loads((registry / "images.lock.json").read_text())
        source = json.loads((Path(materialize.REPO) / "kubernetes" / "images.lock.json").read_text())
        self.assertEqual(lock["registry"]["repository"], "${project}-stg-ecr-${purpose}")
        self.assertEqual([i["digest"] for i in lock["images"]], [i["digest"] for i in source["images"]])
        main = (registry / "main.tf").read_text()
        self.assertIn('file("${path.module}/images.lock.json")', main)
        self.assertNotIn("kubernetes/images.lock.json", main)
        self.assertIn("$${project}-stg-ecr-$${purpose}", (registry / "outputs.tf").read_text())

    def test_unknown_generated_kind_fails(self):
        model = json.loads(json.dumps(self.model))
        model["generated_files"].append({"root": "registry", "path": "x.json", "environments": ["prod"], "kind": "other", "source": "x"})
        with self.assertRaises(SystemExit):
            materialize.materialize("prod", Path(self.tmp.name) / "unknown", model=model)

    def test_stale_path_rewrite_fails(self):
        model = json.loads(json.dumps(self.model))
        model["path_rewrites"].append({"path": "network/variables.tf", "environments": ["prod"], "from": "no such text", "to": "x"})
        with self.assertRaises(SystemExit):
            materialize.materialize("prod", Path(self.tmp.name) / "stale", model=model)


if __name__ == "__main__":
    unittest.main()
