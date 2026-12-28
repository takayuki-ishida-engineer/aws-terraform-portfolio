"""Offline tests of the evidence records of a PR Safety run."""
import copy
from datetime import datetime, timezone
from pathlib import Path
import unittest

import ci_record as subject

ROOT = Path(__file__).resolve().parents[2]
HEAD, BASE, MERGE, TREE = (letter * 40 for letter in "abcd")
NOW = datetime(2026, 12, 25, 9, 0, tzinfo=timezone.utc)
REPORT = {"base": BASE, "head": MERGE, "tested_tree": TREE, "mode": "FULL", "plan_sha256": "e" * 64,
          "identity": {"GITHUB_REPOSITORY": "takayuki-ishida-engineer/aws-terraform-portfolio", "GITHUB_RUN_ID": "101", "GITHUB_RUN_ATTEMPT": "1",
                       "pr": 7, "event_head": HEAD}}
AGGREGATE = {"status": "passed", "tested_tree": TREE, "logical_count": 44, "outcomes": {"shard_contracts": "success", "shard_terraform": "success"}}


class RecordTests(unittest.TestCase):
    def setUp(self):
        self.trusted, self.full = subject.evidence(copy.deepcopy(REPORT), copy.deepcopy(AGGREGATE), ROOT, NOW)

    def verify(self, trusted=None, full=None, **facts):
        return subject.verify(trusted or self.trusted, full or self.full, **({"head": HEAD, "tree": TREE, "root": ROOT} | facts))

    def test_a_complete_full_run_is_read_back(self):
        self.assertEqual(self.verify(), ("101", "1"))
        self.assertEqual((self.full["aggregate_gate"], self.full["completed_at"]), ("PASSED", "2026-12-25T09:00:00Z"))

    def test_impact_mode_gives_a_context_and_no_full_evidence(self):
        trusted, full = subject.evidence(REPORT | {"mode": "IMPACT"}, AGGREGATE, ROOT, NOW)
        self.assertIsNone(full)
        with self.assertRaises(subject.RecordError):
            self.verify(trusted=trusted)

    def test_an_open_aggregate_gives_no_record(self):
        for change in ({"status": "failed"}, {"tested_tree": "f" * 40}):
            with self.subTest(str(change)), self.assertRaisesRegex(subject.RecordError, "aggregate"):
                subject.evidence(REPORT, AGGREGATE | change, ROOT, NOW)

    def test_every_other_fact_is_refused(self):
        def sealed(**changes):
            trusted = self.trusted | changes
            return {"trusted": trusted, "full": self.full | {"context_sha256": subject.digest(trusted)}}
        cases = {
            "other head": ({"head": "f" * 40}, "other_head"), "other tree": ({"tree": "f" * 40}, "other_head"),
            "second attempt": (sealed(run_attempt="2"), "not_a_first_full_run"), "impact": (sealed(mode="IMPACT"), "not_a_first_full_run"),
            "fork": (sealed(repository="someone/aws-terraform-portfolio"), "other_workflow"),
            "changed context": ({"trusted": self.trusted | {"pull_request": 8}}, "other_context"),
            "skipped job": ({"full": self.full | {"jobs": {"shard_contracts": "skipped"}}}, "job_not_successful"),
            "no job": ({"full": self.full | {"jobs": {}}}, "job_not_successful"),
            "other counts": ({"full": self.full | {"counts_sha256": "0" * 64}}, "other_catalog_or_counts"),
            "open gate": ({"full": self.full | {"aggregate_gate": "SKIPPED"}}, "gate"),
            "extra field": ({"full": self.full | {"note": "x"}}, "evidence_fields"),
            "missing field": ({"trusted": {key: value for key, value in self.trusted.items() if key != "base"}}, "context_fields"),
        }
        for name, (facts, reason) in cases.items():
            with self.subTest(name), self.assertRaisesRegex(subject.RecordError, reason):
                self.verify(**facts)


if __name__ == "__main__":
    unittest.main()
