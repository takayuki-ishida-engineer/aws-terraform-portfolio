from copy import deepcopy
from hashlib import sha256
import json
import unittest

from control_readback import SELECTION, load_selection, validate_sensor_plan


CONTROL_SHA256 = "e3fc4535d70a8c096de3f187b2b50888dcd80b6e4b1a7af2d7616e610a4d3e82"


class Controls(unittest.TestCase):
    def setUp(self):
        self.scope={"project":"fixture","account_id":"000000000000","environment":"dev","region":"ca-central-1"}
        self.expected={"inspector_ecr":["arn:aws:ecr:ca-central-1:000000000000:repository/fixture-dev-app"],
                       "macie_s3":["arn:aws:s3:::fixture-dev-data"]}
        self.doc={"scope":self.scope,"owner":"SECURITY_OWNER","budget_ref":"EV-FIXTURE",
                  "services":{s:{"current_settings_sha256":"a"*64,"planned_settings_sha256":"a"*64,
                                 "targets":t,"target_owners":{target:self.scope["account_id"] for target in t},
                                 "mode":"EXISTING_READ_ONLY"} for s,t in self.expected.items()}}

    def test_B04_selected_standard_set_distinct_from_regional_exceptions(self):
        result=load_selection(SELECTION.read_bytes(),digest=CONTROL_SHA256)
        f=result["standards"]["FSBP_1_0_0"]
        c=result["standards"]["CIS_5_0_0"]
        self.assertEqual((len(f["documented_available"]),len(f["regional_exceptions"])),(341,27))
        self.assertEqual((len(c["documented_available"]),c["regional_exceptions"]),(39,["IAM.26"]))
        self.assertIn("CloudTrail.2",f["documented_available"])
        self.assertNotIn("Cognito.1",f["documented_available"])
        self.assertEqual((result["activation"],result["account_readback"]),("BLOCKED","NOT_TESTED"))
        for region, fsbp, cis in (("us-east-1", 5, 0), ("us-east-2", 25, 1)):
            with self.subTest(region=region):
                standards=load_selection(SELECTION.read_bytes(),digest=CONTROL_SHA256,region=region)["standards"]
                self.assertEqual(len(standards["FSBP_1_0_0"]["regional_exceptions"]),fsbp)
                self.assertEqual(len(standards["CIS_5_0_0"]["regional_exceptions"]),cis)

    def test_B04_refuse_drift_and_incomplete_membership(self):
        raw=SELECTION.read_bytes()
        with self.assertRaisesRegex(ValueError,"digest"):
            load_selection(raw+b" ",digest=CONTROL_SHA256)
        doc=json.loads(raw)
        doc["standards"]["CIS_5_0_0"]["controls"].remove("IAM.26")
        mutated=json.dumps(doc).encode()
        with self.assertRaisesRegex(ValueError,"selection-count"):
            load_selection(mutated,digest=sha256(mutated).hexdigest())

    def bind(self, doc):
        raw=json.dumps(doc).encode()
        return validate_sensor_plan(raw,expected_digest=sha256(raw).hexdigest(),scope=self.scope,
                                    approved_targets=self.expected,owner="SECURITY_OWNER",budget_ref="EV-FIXTURE")

    def test_IX01_SC02_AC08_AUD71_existing_sensor_with_scoped_owned_targets(self):
        self.assertEqual(self.bind(self.doc),{"status":"BOUND_OFFLINE","activation":"BLOCKED"})

    def test_IX01_SC02_AC08_AUD71_reject_foreign_scan_or_singleton_mutation(self):
        for service,delta,reason in (
            ("inspector_ecr",{"targets":["arn:aws:ecr:ca-central-1:000000000000:repository/other-dev-app"]},"ownership"),
            ("macie_s3",{"targets":["arn:aws:s3:::*"]},"ownership"),
            ("macie_s3",{"target_owners":{self.expected["macie_s3"][0]:"000000000123"}},"ownership"),
            ("macie_s3",{"planned_settings_sha256":"b"*64},"existing-settings"),
        ):
            doc=deepcopy(self.doc)
            doc["services"][service].update(delta)
            with self.subTest(service=service,reason=reason), self.assertRaisesRegex(ValueError,reason):
                self.bind(doc)
