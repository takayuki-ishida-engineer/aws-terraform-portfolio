"""Offline tests: the order of the roots follows the catalogs, the operator table agrees, and other roots are refused."""
import ast
from pathlib import Path
import unittest

import root_plan as subject

ROOT = Path(__file__).resolve().parents[2]
ROWS, PHASES = subject.plans(*subject.load(ROOT))
WRITTEN = ["tfstate", "network", "registry", "platform", "developer-access", "serverless-api", "api"]
SCOPE = {"project": "sample", "environment": "prod", "region": "ca-central-1"}


def literal(path, name):
    """A constant of a script without importing it."""
    for node in ast.parse((ROOT / path).read_text(encoding="utf-8")).body:
        if isinstance(node, ast.Assign) and [getattr(target, "id", None) for target in node.targets] == [name]:
            return ast.literal_eval(node.value)
    raise AssertionError(name)


class RootPlanTests(unittest.TestCase):
    def test_every_phase_stands_after_what_it_needs(self):
        edges = subject.load(ROOT)[1]["phase_edges"]
        place = {phase: index for index, phase in enumerate(PHASES)}
        self.assertEqual(len(place), sum(len(row["phases"]) for row in ROWS.values()))
        self.assertEqual([edge["edge_id"] for edge in edges if place[edge["producer"]] >= place[edge["consumer"]]], [])

    def test_the_operator_scripts_agree_with_the_catalog(self):
        legacy = {name for name, row in ROWS.items() if row["operation"] == "operator"}
        self.assertEqual(set(literal("scripts/local-workflow/preflight.py", "ENVIRONMENT_INPUTS")), legacy)
        self.assertEqual(set(literal("scripts/local-workflow/preflight.py", "BACKEND_ROOTS")), {name for name in legacy if "S3" in ROWS[name]["backend_modes"]})
        self.assertEqual(set(WRITTEN), legacy)
        self.assertEqual(subject.violations(ROWS, WRITTEN), [])
        text = " ".join((ROOT / "scripts/local-workflow/run.py").read_text(encoding="utf-8").split())
        self.assertIn("Apply roots in this order: tfstate (only for the S3 backend), network, registry, platform, developer-access, then serverless-api and api. "
                      "Destroy in the reverse order.", text)

    def test_a_wrong_order_is_named(self):
        self.assertEqual(subject.violations(ROWS, ["platform", "network"]), ["platform before network"])
        self.assertEqual(subject.violations(ROWS, subject.deploy(ROWS, WRITTEN)), [])

    def test_roots_that_wait_for_each_other_use_the_phase_order(self):
        with self.assertRaisesRegex(subject.PlanError, "needs_phase_order"):
            subject.deploy(ROWS, ["network", "network-protection"])
        self.assertLess(PHASES.index("network:base"), PHASES.index("network-protection:ready"))
        self.assertLess(PHASES.index("network-protection:ready"), PHASES.index("network:protected-routes"))

    def test_unknown_roots_and_wrong_state_are_refused(self):
        self.assertEqual(subject.state_key(ROWS, "network", SCOPE), "sample/prod/ca-central-1/network/terraform.tfstate")
        for call, reason in ((lambda: subject.deploy(ROWS, ["network", "other"]), "unknown_root:other"),
                             (lambda: subject.state_key(ROWS, "other", SCOPE), "unknown_root:other"),
                             (lambda: subject.state_key(ROWS, "tfstate", SCOPE), "local_state_only:tfstate"),
                             (lambda: subject.state_key(ROWS, "network", SCOPE | {"region": "../x"}), "scope"),
                             (lambda: subject.state_key(ROWS, "network", {"project": "sample"}), "scope")):
            with self.subTest(reason), self.assertRaisesRegex(subject.PlanError, reason):
                call()

    def test_a_cycle_is_refused(self):
        edge = {"graph": "deploy", "producer": "a:x", "consumer": "b:x"}
        self.assertEqual(subject.phase_order([edge], {"a:x", "b:x"}), ["a:x", "b:x"])
        with self.assertRaisesRegex(subject.PlanError, "cycle:a:x,b:x"):
            subject.phase_order([edge, {"graph": "deploy", "producer": "b:x", "consumer": "a:x"}], {"a:x", "b:x"})


if __name__ == "__main__":
    unittest.main()
