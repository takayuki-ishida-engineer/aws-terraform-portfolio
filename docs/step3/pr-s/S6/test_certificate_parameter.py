from hashlib import sha256
import json
import unittest

from origin_client_pki import certificate_parameter


class CertificateParameter(unittest.TestCase):
    def test_OP03_AUD89_initial_sentinel_identity_version_and_rotation_writer(self):
        scope={"project":"fixture","environment":"dev","region":"ca-central-1","account_id":"000000000000"}
        row={"scope":scope,"name":"/fixture/dev/ca-central-1/pki/backend-client-certificate-arn",
             "type":"String","version":2,"writer":"S6_ROTATION",
             "value":"arn:aws:acm:ca-central-1:000000000000:certificate/11111111-1111-1111-1111-111111111111",
             "metadata":{"terraform_ignore":["insecure_value"],"prevent_destroy":True},"rotation_active":True}
        def check(r):
            raw=json.dumps(r).encode()
            return certificate_parameter(raw,expected_pin=sha256(raw).hexdigest(),scope=scope,last_version=1,
                                         writer="S6_ROTATION")
        self.assertEqual(check(row)["parameter_version"],2)
        self.assertEqual(check(row|{"value":"UNINITIALIZED","rotation_active":False})["status"],"BLOCKED")
        for delta,reason in (({"value":None},"value"),({"value":row["value"].replace("ca-central-1","us-east-1")},"value"),
                             ({"version":1},"version"),({"writer":"TERRAFORM"},"ownership"),
                             ({"metadata":{"terraform_ignore":["name","insecure_value"],"prevent_destroy":True}},
                              "ownership")):
            with self.subTest(reason=reason), self.assertRaisesRegex(ValueError,reason):
                check(row|delta)
