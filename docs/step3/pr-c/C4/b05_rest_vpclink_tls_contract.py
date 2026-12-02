"""C4 draft contract for private REST VPC Link V2 inputs."""
import re
import unittest
from urllib.parse import urlsplit


def private_integration(*, target, connection_id, context, uri, approved_hostname, insecure, api):
    partition, region, account_id = context
    prefix = f"arn:{partition}:elasticloadbalancing:{region}:{account_id}:loadbalancer/net/"
    if not target.startswith(prefix) or not re.fullmatch(r"[\w-]+/[0-9a-f]{16}", target[len(prefix):]):
        raise ValueError("exact NLB ARN")
    if not connection_id or api != "rest-regional":
        raise ValueError("REST VPC link identity")
    address = urlsplit(uri)
    if (address.scheme != "https" or not approved_hostname or not re.fullmatch(r"[a-z0-9-]+(?:\.[a-z0-9-]+)*\.[a-z][a-z0-9-]*", approved_hostname)
            or address.hostname != approved_hostname or address.username is not None or insecure is not False):
        raise ValueError("TLS origin boundary")
    return {"type": "HTTP_PROXY", "connection_type": "VPC_LINK", "disable_execute_api_endpoint": True}


class Draft(unittest.TestCase):
    def decide(self, **changes):
        baseline = dict(target="arn:aws:elasticloadbalancing:ca-central-1:000000000000:loadbalancer/net/draft/0123456789abcdef",
                        connection_id="vpcfixture", context=("aws", "ca-central-1", "000000000000"),
                        uri="https://backend.example.invalid:443/path", approved_hostname="backend.example.invalid",
                        insecure=False, api="rest-regional")
        return private_integration(**(baseline | changes))

    def test_C4_B05_01(self):
        self.assertEqual(self.decide()["type"], "HTTP_PROXY")

    def test_C4_B05_02(self):
        for change in ({"target": "listener/net/example"}, {"target": "targetgroup/example"},
                       {"context": ("aws", "ca-central-1", "000000000001")},
                       {"api": "http"}, {"connection_id": ""}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.decide(**change)

    def test_C4_B05_03(self):
        for change in ({"uri": "http://backend.example.invalid"}, {"uri": "https://127.0.0.1"},
                       {"approved_hostname": None}, {"insecure": True}):
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, "TLS"):
                self.decide(**change)

    def test_C4_B05_04(self):
        self.assertEqual(self.decide()["connection_type"], "VPC_LINK")
        self.assertIs(self.decide()["disable_execute_api_endpoint"], True)
