"""CI-INT-01 fixed tests, implemented incrementally on the unmerged branch."""
import hashlib
import tempfile
import zipfile
import unittest
from pathlib import Path

from integration_evidence import EvidenceError, SOURCES, capture, target, verify
from integration_provenance import (PRIMARY, SIGNER, ProvenanceError, bind_archive,
                                    manifest_digest, verify_status)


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


class ProvenanceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        self.archive = self.root / "fixture.zip"
        self.executable = self.root / "terraform"
        self.binary = b"synthetic executable bytes, never executed"
        with zipfile.ZipFile(self.archive, "w") as package:
            package.writestr("terraform", self.binary)
        self.executable.write_bytes(self.binary)
        self.executable.chmod(0o700)
        self.digest = hashlib.sha256(self.archive.read_bytes()).hexdigest()
        self.manifest = self.digest + "  fixture.zip\n"
        self.status = ("[GNUPG:] GOODSIG " + SIGNER[-16:] + " fixture\n"
                       "[GNUPG:] VALIDSIG " + SIGNER + " 2026-10-21 1792602083 0 4 0 1 8 00 " + PRIMARY)

    def test_T19_valid_signer_archive_binary_and_path(self):
        self.assertEqual(verify_status(self.status)["primary_fingerprint"], PRIMARY)
        expected = manifest_digest(self.manifest, self.archive.name, self.digest)
        record = bind_archive(self.archive, expected, self.executable, self.root)
        self.assertEqual(record["archive_binary_sha256"], hashlib.sha256(self.binary).hexdigest())
        self.assertEqual(record["archive_binary_sha256"], record["installed_binary_sha256"])
        self.assertNotEqual(record["archive_sha256"], record["installed_binary_sha256"])

    def test_T20_wrong_signer(self):
        with self.assertRaisesRegex(ProvenanceError, "wrong_manifest_signer"):
            verify_status(self.status.replace(PRIMARY, "0" * 40))

    def test_T21_wrong_archive_or_manifest_entry(self):
        with self.assertRaisesRegex(ProvenanceError, "duplicate_manifest_entry"):
            manifest_digest(self.manifest * 2, self.archive.name, self.digest)
        with self.assertRaisesRegex(ProvenanceError, "wrong_or_missing_archive_manifest_entry"):
            manifest_digest(self.manifest.replace("fixture.zip", "wrong.zip"), self.archive.name, self.digest)
        with self.assertRaisesRegex(ProvenanceError, "archive_digest_mismatch"):
            bind_archive(self.archive, "0" * 64, self.executable, self.root)

    def test_T22_wrong_executable_or_path(self):
        self.executable.write_bytes(b"altered binary")
        with self.assertRaisesRegex(ProvenanceError, "installed_binary_digest_mismatch"):
            bind_archive(self.archive, self.digest, self.executable, self.root)
        wrong = self.root / "terraform-wrapper"
        wrong.write_bytes(self.binary)
        wrong.chmod(0o700)
        with self.assertRaisesRegex(ProvenanceError, "unsafe_installed_executable_path"):
            bind_archive(self.archive, self.digest, wrong, self.root)


if __name__ == "__main__":
    unittest.main()
