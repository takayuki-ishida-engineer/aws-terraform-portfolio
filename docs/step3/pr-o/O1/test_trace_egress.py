from hashlib import sha256
import json
import unittest

from datadog_endpoint_binding import trace_egress


class TraceFlow(unittest.TestCase):
    def setUp(self):
        self.scope={"project":"fixture","environment":"dev","partition":"aws","region":"ca-central-1","account_id":"000000000000"}
        self.auth="arn:aws:secretsmanager:ca-central-1:000000000000:secret:fixture-dev-datadog"
        self.url="https://otlp.us3.datadoghq.com/v1/traces"
        self.raw=json.dumps({"improved_rows":[{"site":"US3","signal":"OTLP_HTTP_TRACES","host":"otlp.us3.datadoghq.com",
                        "url":self.url,"auth_header_name":"dd-api-key"}]}).encode()
        self.flow={"scope":self.scope,"site":"US3","flow_id":"DD-F02","destination_host":"otlp.us3.datadoghq.com",
                   "destination_port":443,"protocol":"TCP","source":"ADOT_COLLECTOR","direction":"EGRESS",
                   "tls_sni":"otlp.us3.datadoghq.com","ca_verified":True,"auth_reference":self.auth,
                   "auth_header":"dd-api-key","same_az_nfw":True,"return_path":"SAME_AZ","activation":"BLOCKED"}

    def run_flow(self, observed, pin=None):
        raw=json.dumps(observed).encode()
        return trace_egress(self.raw,endpoint_sha256=sha256(self.raw).hexdigest(),site="US3",url=self.url,
                           flow_bytes=raw,flow_sha256=pin or sha256(raw).hexdigest(),scope=self.scope,
                           approved_auth_ref=self.auth)

    def test_B09_exact_trace_only_egress_with_locked_site_tls_and_auth(self):
        result=self.run_flow(self.flow)
        self.assertEqual((result["status"],result["activation"],result["port"]),("BOUND_OFFLINE","BLOCKED",443))

    def test_B09_fail_closed_foreign_site_host_return_and_missing_receipt(self):
        for change in ({"site":"EU"},{"destination_port":4317},{"direction":"INGRESS"},
                       {"destination_host":"other.invalid"},{"tls_sni":"other.invalid"},
                       {"auth_reference":None},{"ca_verified":False},{"same_az_nfw":False},
                       {"return_path":"OTHER_AZ"},{"activation":"ENABLED"}):
            with self.subTest(change=change), self.assertRaisesRegex(ValueError,"flow-binding"):
                self.run_flow(self.flow|change)
        with self.assertRaisesRegex(ValueError,"flow-digest"):
            self.run_flow(self.flow,"0"*64)
