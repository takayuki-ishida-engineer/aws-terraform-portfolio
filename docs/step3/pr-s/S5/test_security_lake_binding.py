from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location("security_lake_binding", Path(__file__).with_name("security_lake_binding.py"))
binding = importlib.util.module_from_spec(spec)
spec.loader.exec_module(binding)


class SecurityLakeTrail(unittest.TestCase):
    def setUp(self):
        self.scope = {"partition": "aws", "account_id": "000000000000", "region": "ca-central-1",
                      "project": "fixture", "environment": "dev"}
        self.arn = "arn:aws:cloudtrail:us-east-1:000000000001:trail/fixture-org-trail"
        self.record = {"scope": self.scope, "writer_mode": "existing", "trail_arn": self.arn,
                       "organization_trail": True}

    def check(self, record, **delta):
        raw = json.dumps(record).encode()
        return binding.organization_trail(raw, **dict(expected_sha256=sha256(raw).hexdigest(),
            scope=self.scope, expected_arn=self.arn, expected_owner="000000000001", trail_home_region="us-east-1") | delta)

    def test_existing_trail_binds_its_independent_home_region_and_owner(self):
        self.assertEqual(self.check(self.record), {"status": "TRAIL_REFERENCE_MATCH", "activation": "BLOCKED",
                                                  "trail_arn": self.arn})

    def test_creation_personal_trail_and_other_scope_are_refused(self):
        for change in ({"writer_mode": "create"}, {"organization_trail": "true"},
                       {"scope": self.scope | {"environment": "prod"}}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.check(self.record | change)

    def test_untrusted_bytes_or_incorrect_trail_coordinate_are_refused(self):
        for change in ({"expected_sha256": "0" * 64}, {"expected_owner": "000000000003"},
                       {"trail_home_region": "ca-central-1"}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.check(self.record, **change)
