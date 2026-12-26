"""The agents that AWS installs itself: exact record, no second installer in the Source and a protected exclusion tag."""
import json
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[2]
RECORD = json.loads((ROOT / "infra/catalog/managed-agents.json").read_text(encoding="utf-8"))
SOURCES = ("infra/modules", "infra/services", "infra/stacks", "kubernetes")
FIELDS = {"owner", "switched_by", "installs", "eks_addon", "images", "excluded_by", "after_disable", "removal_owner"}


def installers(text, addon):
    """Lines that would install the agent a second time: an add-on resource, a chart or a manifest that names it."""
    return [line for line in text.splitlines() if addon in line and not line.lstrip().startswith(("#", "//"))]


class ManagedAgentTests(unittest.TestCase):
    def test_record_is_complete(self):
        self.assertEqual(set(RECORD["agents"]), {"guardduty-eks", "guardduty-ec2"})
        for name, row in RECORD["agents"].items():
            with self.subTest(name):
                self.assertEqual(set(row), FIELDS)
                self.assertEqual(row["excluded_by"]["tag"] + "=" + row["excluded_by"]["value"], "GuardDutyManaged=false")
                self.assertGreaterEqual(len(row["after_disable"]), 3)
                self.assertRegex(row["removal_owner"], r"^PR-[A-Z]$")

    def test_no_second_installer(self):
        addon = RECORD["agents"]["guardduty-eks"]["eks_addon"]
        found = [str(path.relative_to(ROOT)) for folder in SOURCES for path in sorted((ROOT / folder).rglob("*"))
                 if path.is_file() and path.suffix in {".tf", ".json", ".yaml", ".yml", ".tftpl"}
                 and installers(path.read_text(encoding="utf-8", errors="replace"), addon)]
        self.assertEqual(found, [])

    def test_the_search_finds_an_installer(self):
        addon = RECORD["agents"]["guardduty-eks"]["eks_addon"]
        self.assertTrue(installers('  addon_name = "aws-guardduty-agent"\n', addon))
        self.assertFalse(installers("# aws-guardduty-agent is installed by GuardDuty\n", addon))

    def test_the_switches_exist_in_the_module(self):
        module = (ROOT / "infra/modules/guardduty_protection_plans/main.tf").read_text(encoding="utf-8")
        for row in RECORD["agents"].values():
            self.assertRegex(module, re.escape(row["switched_by"].rsplit("/ ", 1)[1]) + r"\s+=")

    def test_nobody_below_the_platform_changes_the_exclusion(self):
        for path in ("org_security_guardrails/policies/detection.json.tftpl", "permissions_boundaries/policies/common.json.tftpl"):
            self.assertIn('"GuardDutyManaged"', (ROOT / "infra/modules" / path).read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
