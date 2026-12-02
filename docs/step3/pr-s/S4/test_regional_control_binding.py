from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location("regional_control_binding", Path(__file__).with_name("regional_control_binding.py"))
binding = importlib.util.module_from_spec(spec)
spec.loader.exec_module(binding)


class RegionalControl(unittest.TestCase):
    def setUp(self):
        rows = {
            "CloudFront.1": {"control": "DOCUMENTED_NOT_SUPPORTED", "config_recording_types": {}},
            "Fixture.2": {"control": "NOT_LISTED", "config_recording_types": {"AWS::Fixture::Type": "DOCUMENTED_NO"}},
            "Fixture.3": {"control": "NOT_LISTED", "config_recording_types": {}},
            "CloudTrail.2": {"control": "NOT_LISTED", "config_recording_types": {}},
            "ServiceCatalog.1": {"control": "NOT_LISTED", "config_recording_types": {"AWS::ServiceCatalog::Portfolio": "DOCUMENTED_YES"}},
            "RDS.38": {"control": "NOT_LISTED", "config_recording_types": {"AWS::RDS::DBInstance": "DOCUMENTED_NO"}},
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

    def test_reviewed_source_separates_region_standard_and_activation(self):
        with patch.object(binding, "BASE_MATRIX_SHA256", self.pin):
            resolve = lambda c: binding.regional_control(self.raw, expected_sha256=self.pin, region="ca-central-1", control_id=c)
            trail = resolve("CloudTrail.2")
            self.assertEqual(trail["standard_intent"], "MANDATORY_ENABLE")
            self.assertIn("TRAIL_KMS_KEY", trail["activation_prerequisites"])
            self.assertEqual(resolve("ServiceCatalog.1")["cadence"], "Change triggered")
            self.assertEqual(resolve("RDS.38")["config_recording_types"]["AWS::RDS::DBInstance"], "DOCUMENTED_NO")
            self.assertEqual(resolve("RDS.38")["standard_intent"], "NOT_IN_SELECTED_STANDARDS")
            self.assertEqual(resolve("IAM.26")["standard_intent"], "REGIONAL_EXCEPTION")
            self.assertEqual(resolve("CloudFront.1")["exception_relocation"], "EXPLICIT_US_EAST_1_DECISION_REQUIRED")
            self.assertEqual(resolve("Fixture.4")["reason"], "REGIONAL_ROW_MISSING")
            self.assertTrue(all(resolve(control)["activation"] == "BLOCKED" for control in ("CloudTrail.2", "ServiceCatalog.1", "IAM.26")))

    def test_substituted_regional_manifest_is_refused(self):
        with self.assertRaisesRegex(ValueError, "regional-evidence-integrity"):
            binding.regional_control(self.raw + b" ", expected_sha256=self.pin,
                                     region="ca-central-1", control_id="CloudFront.1")
