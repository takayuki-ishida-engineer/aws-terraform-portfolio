"""Local tests for the offline O4 approval-consumption boundary."""
from dataclasses import replace
from datetime import datetime, timedelta, timezone
import importlib.util
from pathlib import Path
import sys
import unittest

MODULE = Path(__file__).resolve().parents[4] / "ops/lambdas/m2a_approval_contract.py"
SPEC = importlib.util.spec_from_file_location("draft_o4_approval", MODULE)
approval_contract = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = approval_contract
SPEC.loader.exec_module(approval_contract)


class DraftConsumption(unittest.TestCase):
    def setUp(self):
        self.issued = datetime(2026, 1, 1, tzinfo=timezone.utc)
        self.scope = approval_contract.Scope("demo", "dev", "aws", "000000000000", "ca-central-1")
        self.approval = approval_contract.Approval(self.scope, "a" * 64, "b" * 64, "fixture", self.issued,
                                                   900, "approval", "operation")
        self.receipt = approval_contract.Consumption("consumption", "approval", "operation", self.issued, 4, 1,
                                                     "transaction", "a" * 64, "owner", 6)
        self.expected = approval_contract.ConsumptionExpectation("consumption", "transaction", "owner", 4, 1, 6)

    def check(self, **delta):
        return approval_contract.first_effect(**{
            "approval": self.approval, "approved_scope": self.scope, "policy_digest": "a" * 64,
            "request_digest": "b" * 64, "target": "fixture", "latest_consumption_receipt": self.receipt,
            "expected_consumption": self.expected, "now": self.issued + timedelta(seconds=1), **delta})

    def test_exact_readback_has_no_side_effect(self):
        self.assertEqual(self.check(), {"eligibility": "DRAFT_ONLY", "side_effect": "PROHIBITED"})

    def test_receipt_string_or_missing_trusted_readback_is_refused(self):
        for delta in ({"latest_consumption_receipt": "CONSUMED_ONCE_VERIFIED"}, {"expected_consumption": None}):
            with self.subTest(delta=delta), self.assertRaisesRegex(approval_contract.Refused, "no-verified"):
                self.check(**delta)

    def test_foreign_approval_operation_or_policy_is_refused(self):
        for field in ("approval_id", "operation_id", "policy_sha256"):
            with self.subTest(field=field), self.assertRaisesRegex(approval_contract.Refused, "consumption-binding"):
                self.check(latest_consumption_receipt=replace(self.receipt, **{field: "other"}))

    def test_receipt_retied_to_other_lease_or_transaction_is_refused(self):
        for field in ("consumption_id", "transaction_id", "lease_owner"):
            with self.subTest(field=field), self.assertRaisesRegex(approval_contract.Refused, "readback-mismatch"):
                self.check(latest_consumption_receipt=replace(self.receipt, **{field: "other"}))

    def test_old_fence_claim_or_resource_state_is_refused(self):
        for field, value in (("fence", 3), ("claim_version", 2), ("state_version", 5)):
            with self.subTest(field=field), self.assertRaisesRegex(approval_contract.Refused, "readback-mismatch"):
                self.check(latest_consumption_receipt=replace(self.receipt, **{field: value}))

    def test_boolean_fence_is_refused(self):
        with self.assertRaisesRegex(approval_contract.Refused, "consumption-versions"):
            self.check(latest_consumption_receipt=replace(self.receipt, fence=True))

    def test_naive_clock_and_consumption_outside_window_are_refused(self):
        with self.assertRaisesRegex(approval_contract.Refused, "unverified-clock"):
            self.check(now=self.issued.replace(tzinfo=None))
        for delta in (-1, 2):
            with self.subTest(delta=delta), self.assertRaisesRegex(approval_contract.Refused, "approval-expired"):
                self.check(latest_consumption_receipt=replace(self.receipt,
                           consumed_at=self.issued + timedelta(seconds=delta)))
        with self.assertRaisesRegex(approval_contract.Refused, "approval-expired"):
            self.check(now=self.issued + timedelta(seconds=900))

    def test_approval_scope_and_request_binding_are_preserved(self):
        for delta in ({"approved_scope": replace(self.scope, environment="prod")}, {"request_digest": "c" * 64}):
            with self.subTest(delta=delta), self.assertRaisesRegex(approval_contract.Refused, "approval-binding"):
                self.check(**delta)
