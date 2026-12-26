"""Offline tests of the DEV inventory in check_committed_values.py. The plan events are synthetic and no Terraform runs.

A shared module may gain an optional resource for PROD. Its declaration must then be listed by name, and no DEV root may
plan it. Every other added, missing, replaced, moved or repeated resource is refused.
"""
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts/local-workflow"))
import check_committed_values as check

# Optional declarations of the shared modules that only PROD selects.
PROD_ONLY = {
    "network": [
        "module.network.aws_route.firewall_nat", "module.network.aws_route.private_firewall", "module.network.aws_route_table.firewall_by_az",
        "module.network.aws_route_table_association.firewall", "module.network.aws_subnet.firewall",
        "module.network.aws_vpc_security_group_ingress_rule.endpoints_https_scoped",
    ],
    "api": ["module.cognito_auth.aws_cognito_risk_configuration.this"],
}


def rows(name):
    return [{"address": address, "mode": "managed", "provider_name": "registry.terraform.io/hashicorp/aws", "change": {"actions": ["create"]}}
            for address in check.LEGACY_INSTANCES[name]]


def event(changes, **plan):
    return [{"type": "test_plan", "@testrun": "committed_values", "@testfile": "tests/committed.tftest.hcl",
             "test_plan": {"plan_format_version": "1.2", "resource_changes": changes, **plan}}]


class DevInventoryTests(unittest.TestCase):
    def test_prod_only_declarations_are_listed_and_never_planned(self):
        for name, added in PROD_ONLY.items():
            planned = {check.normalized_address(address) for address in check.LEGACY_INSTANCES[name]}
            with self.subTest(name):
                self.assertEqual(len(added), len(set(added)))
                self.assertLessEqual(set(added), set(check.LEGACY_DECLARATIONS[name]))
                self.assertEqual(set(added) & planned, set())

    def test_the_listed_plan_is_accepted(self):
        for name, instances in check.LEGACY_INSTANCES.items():
            with self.subTest(name):
                report = check.verify_mock_plan_event(name, event(rows(name)))
                self.assertEqual(report["instance_addresses"], sorted(instances))

    def test_other_plans_are_refused(self):
        for name, added in PROD_ONLY.items():
            first, *rest = rows(name)
            for address in added:
                with self.subTest(planned=address), self.assertRaisesRegex(ValueError, "^instance_inventory:" + name):
                    check.verify_mock_plan_event(name, event([first, *rest, {**first, "address": address + '["ca-central-1a"]'}]))
            cases = {
                "missing": (rest, {}, "instance_inventory"), "repeated": ([first, first, *rest], {}, "unknown_or_duplicate_address"),
                "unknown": ([first, *rest, {**first, "address": "module." + name + ".aws_instance.other"}], {}, "unknown_or_duplicate_address"),
                "replaced": ([{**first, "change": {"actions": ["delete", "create"]}}, *rest], {}, "fresh_mock_action"),
                "deleted": ([{**first, "change": {"actions": ["delete"]}}, *rest], {}, "fresh_mock_action"),
                "moved": ([{**first, "previous_address": "module.other.aws_vpc.this"}, *rest], {}, "fresh_mock_action"),
                "other_provider": ([{**first, "provider_name": "registry.terraform.io/hashicorp/other"}, *rest], {}, "fresh_mock_action"),
                "drift": ([first, *rest], {"resource_drift": [first]}, "test_plan_unexpected_effect"),
            }
            for case, (changes, plan, code) in cases.items():
                with self.subTest(root=name, case=case), self.assertRaisesRegex(ValueError, "^" + code):
                    check.verify_mock_plan_event(name, event(changes, **plan))

    def test_the_source_declares_exactly_the_listed_resources(self):
        catalog = check.preflight.load_root_catalog()
        paths = {row["root_id"]: row["dev_path"] for row in catalog["roots"]}
        for name, declarations in check.LEGACY_DECLARATIONS.items():
            with self.subTest(name):
                self.assertEqual(check.verify_legacy_source(name, ROOT / paths[name], catalog)["declared_address_count"], len(declarations))
        for name, added in PROD_ONLY.items():
            _, call, kind, label = added[0].split(".")
            module = "infra/modules/" + check.LEGACY_MODULES[name][call]
            block = 'resource "' + kind + '" "' + label + '"'
            with TemporaryDirectory(prefix="dev-inventory-") as directory:
                private = Path(directory).resolve()
                for folder in (paths[name], *("infra/modules/" + target for target in ("context", *check.LEGACY_MODULES[name].values()))):
                    (private / folder).mkdir(parents=True)
                    for source in sorted((ROOT / folder).glob("*.tf")):
                        shutil.copyfile(source, private / folder / source.name)
                home = next(source for source in sorted((private / module).glob("*.tf")) if block in source.read_text(encoding="utf-8"))
                text = home.read_text(encoding="utf-8")
                with patch.object(check.preflight, "REPOSITORY", private):
                    check.verify_legacy_source(name, private / paths[name], catalog)
                    for case, changed in {"added": text + '\nresource "aws_vpc" "other" {\n}\n', "renamed": text.replace(block, 'resource "' + kind + '" "other"'),
                                          "repeated": text + "\n" + block + " {\n}\n", "nested_module": text + '\nmodule "other" {\n}\n'}.items():
                        home.write_text(changed, encoding="utf-8")
                        with self.subTest(root=name, case=case), self.assertRaisesRegex(ValueError, "legacy_declaration_inventory|unexpected_nested_module"):
                            check.verify_legacy_source(name, private / paths[name], catalog)


if __name__ == "__main__":
    unittest.main()
