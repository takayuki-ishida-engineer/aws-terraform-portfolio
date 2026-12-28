"""Offline tests of two repository rules: a waiting run is kept, and every changed path has exactly one Writer."""
import json
from pathlib import Path
import unittest

from integration_catalog import CatalogError
from main_fu_registry import exclusive_writer
import safety_checks

ROOT = Path(__file__).resolve().parents[2]
RULES = json.loads((ROOT / "infra/catalog/ownership.json").read_text(encoding="utf-8"))["writer_catalog"]["rules"]
GROUPS = {"pr-safety-ci.yml": "${{ github.workflow }}", "terraform-offline-ci.yml": "Terraform offline CI", "aws-emulator-contracts.yml": "emulator-contracts"}


class QueueRuleTests(unittest.TestCase):
    def test_a_waiting_run_is_kept(self):
        mapping = json.loads((ROOT / "scripts/ci/impact_map.json").read_text(encoding="utf-8"))
        self.assertEqual(set(GROUPS), safety_checks.QUEUED)
        for name in GROUPS:
            text = (ROOT / ".github/workflows" / name).read_text(encoding="utf-8")
            with self.subTest(name):
                self.assertEqual(safety_checks.check_workflow(name, text, mapping), [])
                for wrong in ("", "  queue: single\n"):
                    self.assertIn(name + ":concurrency", safety_checks.check_workflow(name, text.replace("  queue: max\n", wrong), mapping))

    def test_the_groups_stay_so_runs_do_not_multiply(self):
        """One run per workflow at a time, as decided on 2026-11-18. Another group needs its own decision."""
        for name, group in GROUPS.items():
            text = (ROOT / ".github/workflows" / name).read_text(encoding="utf-8")
            with self.subTest(name):
                self.assertEqual(text.count("\nconcurrency:\n  group: " + group + "\n  queue: max\n  cancel-in-progress: false\n"), 1)


class WriterRuleTests(unittest.TestCase):
    def test_exactly_one_writer_or_a_refusal(self):
        self.assertEqual(exclusive_writer(RULES, "scripts/ci/impact.py"), "CI-INT")
        self.assertEqual(exclusive_writer(RULES, "infra/modules/kms_domain_keys/main.tf"), "PR-S")
        with self.assertRaisesRegex(CatalogError, "main_fu_source_writer_unassigned:nowhere/new.tf"):
            exclusive_writer(RULES, "nowhere/new.tf")
        with self.assertRaisesRegex(CatalogError, "main_fu_source_writer_not_exclusive:kubernetes/images.lock.json"):
            exclusive_writer(RULES, "kubernetes/images.lock.json")

    def test_every_registered_test_and_catalog_has_a_writer(self):
        register = json.loads((ROOT / "tests/prod-source-tests.json").read_text(encoding="utf-8"))
        paths = [*register["tests"], *(path.relative_to(ROOT).as_posix() for path in (ROOT / "infra/catalog").glob("*.json"))]
        for path in paths:
            with self.subTest(path):
                self.assertTrue(exclusive_writer(RULES, path))


if __name__ == "__main__":
    unittest.main()
