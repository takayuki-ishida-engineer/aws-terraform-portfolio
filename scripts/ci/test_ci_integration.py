"""CI-INT-01 fixed tests, implemented incrementally on the unmerged branch."""
import tempfile
import unittest
from pathlib import Path

from integration_evidence import EvidenceError, SOURCES, capture, target, verify


class ExternalReferenceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.env = {"GITHUB_REPOSITORY": "example/fixture", "GITHUB_RUN_ID": "123",
                    "GITHUB_RUN_ATTEMPT": "1", "GITHUB_JOB": "fixture", "GITHUB_SHA": "a" * 40,
                    "GITHUB_WORKFLOW_REF": "example/fixture/.github/workflows/ci.yml@refs/pull/1/merge"}
        for step, services in SOURCES.items():
            for service in services:
                target(self.root, service).write_bytes(b'{"fixture":true}\n')
                capture(self.root, step, service, self.env)

    def test_T24_five_external_data_exact_receipts(self):
        first = verify(self.root, "reference", self.env)
        second = verify(self.root, "lambda_workload", self.env)
        self.assertEqual({r["service"] for r in first + second}, {"ec2", "sso", "secretsmanager", "logs", "kms"})
        self.assertEqual(first[-1], second[0])
        for record in first + second:
            self.assertEqual(record["identity"]["GITHUB_RUN_ATTEMPT"], "1")
            self.assertEqual(len(record["sha256"]), 64)
            self.assertTrue(record["uri"].endswith("/" + record["service"] + ".json"))

    def test_T25_changed_external_bytes(self):
        target(self.root, "secretsmanager").write_bytes(b'{"fixture":false}\n')
        for step in SOURCES:
            with self.subTest(step=step), self.assertRaisesRegex(EvidenceError, "reference_bytes_changed:secretsmanager"):
                verify(self.root, step, self.env)


if __name__ == "__main__":
    unittest.main()
