"""Offline tests of the signature conditions with a key that exists only while the test runs."""
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest

import signatures as subject

DIGEST, OTHER = "sha256:" + "a" * 64, "sha256:" + "b" * 64
REPOSITORY = "000000000000.dkr.ecr.ca-central-1.amazonaws.com/project-prod-ecr-synthetic-app"
SIGNER, ISSUER = "https://example.invalid/project/release", "https://issuer.example.invalid"


def key_pair(folder, name):
    private, public = Path(folder) / (name + ".private"), Path(folder) / (name + ".public")
    subprocess.run(["openssl", "ecparam", "-name", "prime256v1", "-genkey", "-noout", "-out", str(private)], check=True, capture_output=True, timeout=30)
    subprocess.run(["openssl", "ec", "-in", str(private), "-pubout", "-out", str(public)], check=True, capture_output=True, timeout=30)
    return private, public.read_bytes()


def sign(private, raw):
    return subprocess.run(["openssl", "dgst", "-sha256", "-sign", str(private)], input=raw, check=True, capture_output=True, timeout=30).stdout


class SignatureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.folder = TemporaryDirectory()
        cls.addClassCleanup(cls.folder.cleanup)
        cls.private, cls.public = key_pair(cls.folder.name, "signer")
        cls.stranger, cls.foreign = key_pair(cls.folder.name, "stranger")
        cls.raw = subject.payload(REPOSITORY, DIGEST, SIGNER, ISSUER)
        cls.signature = sign(cls.private, cls.raw)

    def verify(self, **changes):
        facts = {"raw": self.raw, "signature": self.signature, "public_key": self.public, "repository": REPOSITORY, "digest": DIGEST,
                 "subject": SIGNER, "issuer": ISSUER, "release": False} | changes
        return subject.verify(facts.pop("raw"), facts.pop("signature"), facts.pop("public_key"), **facts)

    def test_the_right_digest_key_and_signer_pass(self):
        self.assertEqual(self.verify(), DIGEST)

    def test_every_other_fact_is_refused(self):
        tag = subject.payload(REPOSITORY, "latest", SIGNER, ISSUER)
        for name, changes, reason in (
                ("other digest", {"digest": OTHER}, "other_image"), ("tag", {"digest": "latest"}, "digest_reference_needed"),
                ("other key", {"public_key": self.foreign}, "signature"), ("other signer", {"subject": SIGNER + "/fork"}, "other_signer"),
                ("other issuer", {"issuer": "https://other.example.invalid"}, "other_signer"), ("other repository", {"repository": REPOSITORY + "-copy"}, "other_repository"),
                ("changed payload", {"raw": self.raw.replace(b"synthetic-app", b"synthetic-apq")}, "signature"),
                ("signature of another image", {"raw": tag, "signature": sign(self.private, tag)}, "other_image"),
                ("signed by a stranger", {"signature": sign(self.stranger, self.raw)}, "signature")):
            with self.subTest(name), self.assertRaisesRegex(subject.SignatureError, "^" + reason + "$"):
                self.verify(**changes)

    def test_a_test_identity_never_signs_a_release(self):
        with self.assertRaisesRegex(subject.SignatureError, "synthetic_signer"):
            self.verify(release=True)


if __name__ == "__main__":
    unittest.main()
