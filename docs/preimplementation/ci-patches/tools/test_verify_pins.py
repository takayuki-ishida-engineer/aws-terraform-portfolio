"""Offline tests for verify_pins.py (candidate; not run). No network is used."""
import copy
import hashlib
import json
import pathlib
import sys
import tempfile
import unittest

sys.dont_write_bytecode = True
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import verify_pins  # noqa: E402

DIGEST = "sha256:" + "a" * 64
VALID = {
    "status": "PREIMPLEMENTATION_PIN_RECORD",
    "helm_https_charts": [{"chart": "vault", "version": "0.35.0", "url": "https://helm.example.com/vault-0.35.0.tgz", "sha256": "b" * 64}],
    "oci_charts": [{"chart": "karpenter", "version": "1.15.4", "oci_ref": "oci://public.ecr.aws/karpenter/karpenter",
                    "manifest_digest": DIGEST, "chart_layer_digest": DIGEST}],
    "images": [{"ref": "registry.example.com/team/image:1.0.0", "digest": DIGEST, "platforms": {"linux/amd64": DIGEST}}],
    "not_verified": ["example gap"],
}


class Check(unittest.TestCase):
    def test_valid_document(self):
        verify_pins.check(copy.deepcopy(VALID))

    def test_repository_pins_file(self):
        path = pathlib.Path(__file__).resolve().parents[3] / "kubernetes/gitops/pins.preimplementation.json"
        verify_pins.load(path)

    def mutated(self, mutate):
        data = copy.deepcopy(VALID)
        mutate(data)
        with self.assertRaises(verify_pins.PinError):
            verify_pins.check(data)

    def test_rejects_plain_http_chart(self):
        self.mutated(lambda d: d["helm_https_charts"][0].update(url="http://helm.example.com/vault-0.35.0.tgz"))

    def test_rejects_credentials_in_url(self):
        self.mutated(lambda d: d["helm_https_charts"][0].update(url="https://user:token@helm.example.com/vault-0.35.0.tgz"))

    def test_rejects_short_sha256(self):
        self.mutated(lambda d: d["helm_https_charts"][0].update(sha256="abc"))

    def test_rejects_tag_only_image(self):
        self.mutated(lambda d: d["images"][0].update(digest="1.0.0"))

    def test_rejects_digest_in_oci_ref(self):
        self.mutated(lambda d: d["oci_charts"][0].update(oci_ref="oci://public.ecr.aws/karpenter/karpenter@" + DIGEST))

    def test_rejects_duplicate_image(self):
        self.mutated(lambda d: d["images"].append(copy.deepcopy(d["images"][0])))

    def test_rejects_unknown_platform(self):
        self.mutated(lambda d: d["images"][0]["platforms"].update({"darwin/amd64": DIGEST}))

    def test_rejects_malformed_platform(self):
        self.mutated(lambda d: d["images"][0]["platforms"].update({"linux/x86_64": DIGEST}))

    def test_accepts_windows_platform_from_an_image_index(self):
        data = copy.deepcopy(VALID)
        data["images"][0]["platforms"]["windows/amd64"] = DIGEST
        verify_pins.check(data)

    def test_rejects_other_status(self):
        self.mutated(lambda d: d.update(status="LOCK"))


class VerifyArchive(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.root = pathlib.Path(self.directory.name)

    def tearDown(self):
        self.directory.cleanup()

    def write(self, name, body):
        path = self.root / name
        path.write_bytes(body)
        return path

    def test_https_archive_match_and_mismatch(self):
        body = b"chart"
        data = copy.deepcopy(VALID)
        data["helm_https_charts"][0]["sha256"] = hashlib.sha256(body).hexdigest()
        self.assertTrue(verify_pins.verify_archive(data, self.write("vault-0.35.0.tgz", body))["match"])
        self.assertFalse(verify_pins.verify_archive(data, self.write("vault-0.35.0.tgz", b"tampered"))["match"])

    def test_oci_archive_uses_layer_digest(self):
        body = b"oci chart"
        data = copy.deepcopy(VALID)
        data["oci_charts"][0]["chart_layer_digest"] = "sha256:" + hashlib.sha256(body).hexdigest()
        self.assertTrue(verify_pins.verify_archive(data, self.write("karpenter-1.15.4.tgz", body))["match"])

    def test_oci_without_layer_digest_fails_closed(self):
        data = copy.deepcopy(VALID)
        data["oci_charts"][0]["chart_layer_digest"] = None
        with self.assertRaises(verify_pins.PinError):
            verify_pins.verify_archive(data, self.write("karpenter-1.15.4.tgz", b"x"))

    def test_unpinned_archive_fails_closed(self):
        with self.assertRaises(verify_pins.PinError):
            verify_pins.verify_archive(copy.deepcopy(VALID), self.write("other-1.0.0.tgz", b"x"))

    def test_fetch_requires_empty_destination(self):
        self.write("leftover", b"x")
        with self.assertRaises(verify_pins.PinError):
            verify_pins.fetch(copy.deepcopy(VALID), self.root)


class Main(unittest.TestCase):
    def test_check_command_reports_error_as_json(self):
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as handle:
            json.dump({"status": "LOCK"}, handle)
        try:
            self.assertEqual(verify_pins.main(["check", handle.name]), 2)
        finally:
            pathlib.Path(handle.name).unlink()


if __name__ == "__main__":
    unittest.main()
