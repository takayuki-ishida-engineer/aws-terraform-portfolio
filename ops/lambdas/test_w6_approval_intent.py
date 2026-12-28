"""Offline W6 request-shape tests. No clients or runtime authorization."""
import unittest
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from m2a_approval_contract import Approval, Scope, ConsumptionExpectation, Refused, consume_intent


class W6ConsumeTests(unittest.TestCase):
    def setUp(self):
        self.t = datetime(2026, 1, 1, tzinfo=timezone.utc)
        self.a = Approval(Scope("sample","prod","aws","000000000000","ca-central-1"),
                          "1"*64, "2"*64, "offline-resource", self.t, 900, "a1", "op1")
        self.x = ConsumptionExpectation("r1","tx1","reader",4,2,6)

    def intent(self, a=None, now=None, expected=None):
        return consume_intent(a or self.a, binding="3"*64, now=now or self.t,
                              receipt_id="r1", expected=expected or self.x)

    def test_bounds(self):
        for ttl in (1,900):
            with self.subTest(ttl=ttl):
                self.assertEqual(len(self.intent(replace(self.a, ttl_seconds=ttl))["TransactItems"]), 2)
        for ttl in (0,901,True):
            with self.subTest(ttl=ttl), self.assertRaises(Refused):
                self.intent(replace(self.a, ttl_seconds=ttl))

    def test_closed_interval_end_and_future_issue(self):
        for now in (self.t + timedelta(seconds=900), self.t - timedelta(seconds=1),
                    self.t.replace(tzinfo=None)):
            with self.subTest(now=now), self.assertRaises(Refused):
                self.intent(now=now)

    def test_single_operation_across_approvals(self):
        u,p = self.intent()["TransactItems"]
        u2,p2 = self.intent(replace(self.a, approval_id="a2"))["TransactItems"]
        self.assertNotEqual(u["Update"]["Key"]["SK"], u2["Update"]["Key"]["SK"])
        self.assertEqual(p["Put"]["Item"]["PK"], p2["Put"]["Item"]["PK"])
        self.assertEqual(p["Put"]["ConditionExpression"], "attribute_not_exists(PK)")
        self.assertIn("#e > :n", u["Update"]["ConditionExpression"])
        self.assertIn("#f = :f", u["Update"]["ConditionExpression"])

    def test_reject_stale_fence_or_wrong_receipt(self):
        for x in (replace(self.x,fence=0), replace(self.x,consumption_id="r2")):
            with self.subTest(x=x), self.assertRaises(Refused):
                self.intent(expected=x)
