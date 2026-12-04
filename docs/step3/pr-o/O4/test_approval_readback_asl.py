import json
from pathlib import Path
import unittest

SOURCE = Path(__file__).resolve().parents[4] / "ops/state-machines/o4-approval-readback.asl.json"


class ApprovalReadbackASL(unittest.TestCase):
    def setUp(self):
        machine = json.loads(SOURCE.read_text())
        self.start = machine["StartAt"]
        self.states = machine["States"]

    def evaluate(self, rule, payload):
        if "And" in rule:
            return all(self.evaluate(child, payload) for child in rule["And"])
        if "Or" in rule:
            return any(self.evaluate(child, payload) for child in rule["Or"])
        key = rule["Variable"][2:]
        if "IsPresent" in rule:
            return (key in payload) == rule["IsPresent"]
        if "IsString" in rule:
            return isinstance(payload.get(key), str) == rule["IsString"]
        self.assertIn(key, payload)
        self.assertIsInstance(payload[key], str)
        return payload[key] == rule["StringEquals"]

    def trace(self, payload):
        """Walk the pinned Choice/Pass subset in the offline test."""
        name = self.start
        for _ in self.states:
            state = self.states[name]
            if state["Type"] == "Pass":
                self.assertTrue(state["End"])
                return state["Result"]
            self.assertEqual(state["Type"], "Choice")
            name = state["Default"]
            for choice in state["Choices"]:
                if self.evaluate(choice, payload):
                    name = choice["Next"]
                    break
        self.fail("unexpected cycle in offline readback")

    def test_only_verified_approval_and_success_project_completion(self):
        value = self.trace({"approval": "CONSUMED_ONCE_VERIFIED", "execution": "Success"})
        self.assertEqual(value, {"status": "EXECUTION_SUCCESS_READBACK", "side_effect": "PROHIBITED"})

    def test_approval_does_not_substitute_for_pending_or_missing_execution(self):
        for pending in ("Waiting", "Pending", "InProgress"):
            with self.subTest(pending=pending):
                self.assertEqual(self.trace({"approval": "CONSUMED_ONCE_VERIFIED", "execution": pending})["status"],
                                 "EXECUTION_PENDING_READBACK")
        for invalid in ({"approval": "CONSUMED_ONCE_VERIFIED"},
                        {"approval": "CONSUMED_ONCE_VERIFIED", "execution": None},
                        {"approval": False, "execution": "Success"}):
            with self.subTest(invalid=invalid):
                self.assertEqual(self.trace(invalid)["status"], "BLOCKED")

    def test_denial_expiry_failure_stopped_and_unknown_are_blocked(self):
        for approval, execution in (("Denied", "Success"), ("Expired", "Success"), ("Duplicate", "Success"),
                                    ("CONSUMED_ONCE_VERIFIED", "Failed"), ("CONSUMED_ONCE_VERIFIED", "Cancelled"),
                                    ("CONSUMED_ONCE_VERIFIED", "TimedOut"), ("CONSUMED_ONCE_VERIFIED", "Unknown")):
            with self.subTest(approval=approval, execution=execution):
                self.assertEqual(self.trace({"approval": approval, "execution": execution}),
                                 {"status": "BLOCKED", "side_effect": "PROHIBITED"})

    def test_no_task_or_retry_in_offline_machine(self):
        self.assertEqual({state["Type"] for state in self.states.values()}, {"Pass", "Choice"})
        self.assertTrue(all(not {"Resource", "Retry", "Catch"} & state.keys() for state in self.states.values()))

    def test_approval_ttl_design_max_keeps_runtime_blocked(self):
        ops = Path(__file__).resolve().parent.parent
        for fu in ("O3", "O4", "O5", "O7"):
            with self.subTest(fu=fu):
                doc = json.loads((ops / fu / "m2a-contract.json").read_text())
                row, = (item for item in doc["binding_inputs"] if item["name"] == "approval_max_ttl_seconds")
                self.assertEqual((row["value"], row["status"]), (900, "DRAFT_VALUE_FIXED"))
                self.assertEqual(doc["readiness"], "BLOCKED")
                self.assertFalse(doc["formal_writer"])
