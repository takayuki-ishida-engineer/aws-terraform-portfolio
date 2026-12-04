import unittest

from draft_queue_readback import queue_readback
from integration_premerge import Refusal, canonical


class QueueReadback(unittest.TestCase):
    def setUp(self):
        self.scope = {"repository": "fixture/portfolio", "pr": 27,
                      "workflow": ".github/workflows/pr-safety-ci.yml", "group": "pr-safety-27"}
        self.runs = [{"id": n, "position": n, "attempt": 1, "head": "a" * 40, "base": "b" * 40,
                      "tree": "c" * 40, "status": "queued" if n <= 100 else "cancelled"}
                     for n in range(1, 102)]

    def evaluate(self, before, after, *, retained=(1, 2, 3), total=None, scope=None, expected=None):
        prior = {"scope": self.scope, "complete": True, "total": len(before), "runs": before}
        current = {"scope": scope or self.scope, "complete": True,
                   "total": len(after) if total is None else total, "runs": after}
        return queue_readback(prior, current, scope=self.scope, prior_digest=canonical(prior),
                              current_digest=canonical(current) if expected is None else expected,
                              retained=retained)

    def test_CI_04_CI_05_AUD63_G2_002_preserve_three_and_explain_101st(self):
        self.assertEqual(self.evaluate(self.runs[:3], self.runs[:3]),
                         {"retained": [1, 2, 3], "overflow_cancelled": [], "authorization": "READBACK_ONLY"})
        self.assertEqual(self.evaluate(self.runs[:100], self.runs)["overflow_cancelled"], [101])

    def test_CI_04_CI_05_AUD63_G2_002_refuse_unproven_retention(self):
        before = self.runs[:100]
        for after, options, reason in (
            (self.runs, {"total": 102}, "queue_incomplete"),
            (self.runs, {"scope": self.scope | {"pr": 28}}, "queue_incomplete"),
            (self.runs, {"expected": "0" * 64}, "queue_anchor"),
            ([self.runs[0] | {"attempt": 2}, *self.runs[1:]], {}, "queue_retained_run"),
            ([*self.runs[:100], self.runs[100] | {"status": "queued"}], {}, "queue_overflow_pending"),
            ([*self.runs[:50], self.runs[50] | {"status": "cancelled"}, *self.runs[51:]], {},
             "queue_cancelled_within_capacity"),
        ):
            with self.subTest(reason=reason), self.assertRaisesRegex(Refusal, reason):
                self.evaluate(before, after, **options)
