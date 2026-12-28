"""Offline tests of the release exceptions: limits, digest binding, and the wall between release and runtime exceptions."""
import copy
from datetime import date
from pathlib import Path
import re
import unittest

import release_exceptions as subject

ROOT = Path(__file__).resolve().parents[2]
TODAY = date(2026, 12, 25)
DIGEST = "sha256:" + "a" * 64
ROW = {"id": "RX-2026-001", "finding": "CVE-2026-12345", "severity": "HIGH", "known_exploited": False, "purpose": "synthetic-app", "digest": DIGEST,
       "reason": "The vulnerable function is not reachable from any entrance.", "protection": "The endpoint is private and the policy denies the path.",
       "decision": "OD-SAMPLE-01", "approved_on": "2026-12-20", "expires_on": "2027-01-15"}


def table(*rows):
    return {"schema": "release-exceptions-v1", "about": "x", "exceptions": [copy.deepcopy(row) for row in rows]}


class ReleaseExceptionTests(unittest.TestCase):
    def test_committed_table_is_valid(self):
        self.assertEqual(subject.problems(subject.load(ROOT), TODAY), [])

    def test_one_reviewed_entry_reaches_only_its_digest(self):
        self.assertEqual(subject.problems(table(ROW), TODAY), [])
        self.assertEqual(subject.trivyignore(table(ROW), DIGEST, TODAY), "CVE-2026-12345 exp:2027-01-15\n")
        self.assertEqual(subject.trivyignore(table(ROW), "sha256:" + "b" * 64, TODAY), "")

    def test_what_is_never_excepted(self):
        for name, change, reason in (("critical", {"severity": "CRITICAL"}, ":never excepted"), ("exploited", {"known_exploited": True}, ":never excepted"),
                                     ("expired", {"expires_on": "2026-12-25"}, ":expired or too long"), ("too long", {"expires_on": "2027-01-25"}, ":expired or too long"),
                                     ("future", {"approved_on": "2026-12-26"}, ":expired or too long"), ("no reason", {"reason": "later"}, ":reason and protection"),
                                     ("tag", {"digest": "latest"}, ":fields"), ("no decision", {"decision": "agreed"}, ":fields"), ("extra", {"owner": "x"}, ":fields")):
            with self.subTest(name):
                self.assertEqual(subject.problems(table(ROW | change), TODAY), ["RX-2026-001" + reason])
                with self.assertRaises(ValueError):
                    subject.trivyignore(table(ROW | change), DIGEST, TODAY)

    def test_an_entry_stands_once(self):
        self.assertEqual(subject.problems(table(ROW, ROW | {"id": "RX-2026-002"}), TODAY), ["RX-2026-002:twice"])

    def test_release_and_runtime_exceptions_never_meet(self):
        release = [path for folder in ("cicd", ".github/workflows") for path in (ROOT / folder).rglob("*") if path.suffix in (".py", ".yml", ".sh")
                   and not path.name.startswith("test_")]
        self.assertTrue(release)
        for path in release:
            with self.subTest(str(path)):
                self.assertIsNone(re.search(r"dynamodb\s+(?:get-item|query|scan)|client\([\"']dynamodb|ddb-response|ops-findings", path.read_text(encoding="utf-8")))
        for path in (ROOT / "ops").rglob("*.py"):
            with self.subTest(str(path)):
                self.assertNotIn("release-exceptions", path.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
