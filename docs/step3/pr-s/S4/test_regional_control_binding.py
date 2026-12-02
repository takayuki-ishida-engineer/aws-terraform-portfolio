from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location("regional_control_binding", Path(__file__).with_name("regional_control_binding.py"))
binding = importlib.util.module_from_spec(spec)
spec.loader.exec_module(binding)


class RegionalControl(unittest.TestCase):
    def setUp(self):
        rows = {
            "CloudFront.1": {"control": "DOCUMENTED_NOT_SUPPORTED", "config_recording_types": {}},
            "Fixture.2": {"control": "NOT_LISTED", "config_recording_types": {"AWS::Fixture::Type": "DOCUMENTED_NO"}},
            "Fixture.3": {"control": "NOT_LISTED", "config_recording_types": {}},
        }
        self.raw = json.dumps({"by_region": {"ca-central-1": rows}}).encode()
        self.pin = sha256(self.raw).hexdigest()

    def test_documented_control_and_config_exclusions(self):
        for control_id, reason in (("CloudFront.1", "CONTROL_DOCUMENTED_UNAVAILABLE"),
                                   ("Fixture.2", "CONFIG_RESOURCE_TYPE_DOCUMENTED_UNAVAILABLE")):
            with self.subTest(control_id=control_id):
                self.assertEqual(binding.regional_control(self.raw, expected_sha256=self.pin,
                    region="ca-central-1", control_id=control_id), {"activation": "BLOCKED", "reason": reason})

    def test_unlisted_and_missing_support_never_enable(self):
        for control_id, reason in (("Fixture.3", "CONTROL_SUPPORT_NOT_ESTABLISHED"),
                                   ("Fixture.4", "REGIONAL_ROW_MISSING")):
            with self.subTest(control_id=control_id):
                self.assertEqual(binding.regional_control(self.raw, expected_sha256=self.pin,
                    region="ca-central-1", control_id=control_id), {"activation": "BLOCKED", "reason": reason})

    def test_substituted_regional_manifest_is_refused(self):
        with self.assertRaisesRegex(ValueError, "regional-evidence-integrity"):
            binding.regional_control(self.raw + b" ", expected_sha256=self.pin,
                                     region="ca-central-1", control_id="CloudFront.1")
