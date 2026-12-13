"""Offline tests for configure_project.py (pass 11, written, not run). No network."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import configure_project as cp  # noqa: E402


class Plan(unittest.TestCase):
    def want(self):
        return cp.desired(cp.load(), "demo")

    def test_names(self):
        want = self.want()
        self.assertEqual(want["gate"], "demo-gate")
        self.assertIn({"key": "demo-sample-api", "name": "demo sample-api"}, want["projects"])

    def test_plan_mode_writes_everything(self):
        calls = cp.plan_calls(self.want())
        paths = [c[1] for c in calls]
        self.assertEqual(paths.count("api/projects/create"), 3)
        self.assertEqual(paths.count("api/qualitygates/create_condition"), 4)
        self.assertTrue(all(c[2].get("visibility", "private") == "private" for c in calls))

    def test_idempotent_when_state_matches(self):
        want = self.want()
        state = {"projects": {p["key"] for p in want["projects"]},
                 "gate": {"conditions": {c["metric"]: {"id": "1", "op": c["op"], "error": c["error"]} for c in want["conditions"]}}}
        paths = {c[1] for c in cp.plan_calls(want, state)}
        self.assertEqual(paths, {"api/qualitygates/select", "api/new_code_periods/set"})

    def test_drifted_condition_is_updated(self):
        want = self.want()
        conds = {c["metric"]: {"id": "1", "op": c["op"], "error": c["error"]} for c in want["conditions"]}
        conds["new_coverage"]["error"] = "50"
        calls = cp.plan_calls(want, {"projects": {p["key"] for p in want["projects"]}, "gate": {"conditions": conds}})
        self.assertIn("api/qualitygates/update_condition", [c[1] for c in calls])

    def test_refusals(self):
        with self.assertRaises(cp.ConfigError):
            cp.desired(cp.load(), "Bad_Project")
        with self.assertRaises(cp.ConfigError):
            cp.Client("http://sonar.example.invalid", "x")


if __name__ == "__main__":
    unittest.main()
