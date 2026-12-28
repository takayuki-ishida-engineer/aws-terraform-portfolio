"""Offline tests of the history scan with made-up values in a throwaway repository. The values are built while the test runs."""
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest

import history_scan as subject

LETTERS = "Qx7Rk2Vz9Lm4Tp8Wn3Bj6Hs5Dg1Fy0Ca"
VALUES = {
    "aws-access-key-id": "AKI" + "A" + "QX7RK2VZ9LM4TP8W",
    "private-key": "-----BEGIN " + "PRIVATE KEY-----",
    "github-token": "gh" + "p_" + (LETTERS + LETTERS)[:36],
    "signed-token": "ey" + "J" + LETTERS[:20] + ".ey" + "J" + LETTERS[:20] + "." + LETTERS[:20],
    "password-in-address": "postgres://app:" + LETTERS[:16] + "@db.example.invalid",
    "assigned-value": 'api_key = "' + LETTERS[:28] + '"',
}
HARMLESS = ['password = "example-password-for-the-fixture"', 'token: "${vault_token_reference_name}"', "digest sha256:" + "a" * 64,
            'secret_name = "/project/prod/alb-origin-header"', "arn:aws:secretsmanager:ca-central-1:000000000000:secret:sample"]


class HistoryScanTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.git("init", "-q", "--template=", "-b", "main")

    def git(self, *arguments):
        environment = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"), "HOME": str(self.root), "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": "/dev/null",
                       "GIT_AUTHOR_NAME": "test", "GIT_AUTHOR_EMAIL": "test@example.invalid", "GIT_COMMITTER_NAME": "test", "GIT_COMMITTER_EMAIL": "test@example.invalid"}
        subprocess.run(["git", "-C", str(self.root), *arguments], env=environment, check=True, capture_output=True, timeout=60)

    def commit(self, text, message="change"):
        """One more commit. The refs look like a complete copy of a repository on GitHub."""
        (self.root / "file.txt").write_bytes(text if isinstance(text, bytes) else text.encode() + b"\n")
        self.git("add", "file.txt")
        self.git("commit", "-q", "-m", message)
        for ref in ("refs/remotes/origin/main", "refs/remotes/pull/1"):
            self.git("update-ref", ref, "HEAD")

    def test_each_kind_is_found_and_never_printed(self):
        for rule, value in VALUES.items():
            with self.subTest(rule):
                found = subject.findings("x = " + value if rule != "assigned-value" else value)
                self.assertIn(rule, [name for name, _, _ in found])
                self.assertNotIn(value, json.dumps(found))

    def test_references_and_dummies_stay_quiet(self):
        for line in HARMLESS:
            with self.subTest(line):
                self.assertEqual(subject.findings(line), [])

    def test_a_removed_value_and_a_commit_message_are_found(self):
        self.commit("first")
        self.assertEqual(subject.scan(self.root)["status"], "NO_FINDING_IN_SCOPE")
        self.commit(VALUES["aws-access-key-id"])
        self.commit("clean again", "see " + VALUES["github-token"])
        report = subject.scan(self.root)
        self.assertEqual(report["status"], "FINDINGS")
        self.assertEqual({(row["rule"], row["type"]) for row in report["findings"]}, {("aws-access-key-id", "blob"), ("github-token", "commit")})
        self.assertEqual({row["path"] for row in report["findings"]}, {"file.txt", ""})
        self.assertFalse([value for value in VALUES.values() if value in json.dumps(report)])

    def test_the_report_names_its_scope(self):
        self.commit("first")
        self.commit(b"\0binary " + VALUES["github-token"].encode())
        self.git("tag", "-a", "v1", "-m", "see " + VALUES["aws-access-key-id"])
        report = subject.scan(self.root)
        self.assertEqual(report["scope"], {"refs": 4, "branches": 1, "pull_request_heads": 1, "tags": 1, "commits": 2, "annotated_tags": 1, "files": 2, "binary_files": 1})
        self.assertEqual({(row["rule"], row["type"]) for row in report["findings"]}, {("github-token", "blob"), ("aws-access-key-id", "tag")})
        self.assertIn("objects that no ref reaches", report["not_searched"])

    def test_a_missing_kind_of_ref_is_a_gap(self):
        self.commit("one")
        for ref, gap in (("refs/remotes/pull/1", "no pull request heads in the copy"), ("refs/remotes/origin/main", "no branches in the copy")):
            self.git("update-ref", "-d", ref)
            report = subject.scan(self.root)
            self.assertEqual((report["status"], gap in report["gaps"]), ("INCOMPLETE", True))

    def test_a_gap_is_never_clean(self):
        self.commit("one")
        limit, subject.LIMIT = subject.LIMIT, 1
        self.addCleanup(setattr, subject, "LIMIT", limit)
        report = subject.scan(self.root)
        self.assertEqual((report["status"], bool(report["gaps"])), ("INCOMPLETE", True))


if __name__ == "__main__":
    unittest.main()
