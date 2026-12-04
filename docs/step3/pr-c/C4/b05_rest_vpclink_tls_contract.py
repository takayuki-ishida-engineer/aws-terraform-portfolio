"""C4 draft contract for private REST VPC Link V2 inputs."""
import re
import unittest
from datetime import datetime, timedelta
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


def review_vpc_link_binding(*, link_id, target, previous_id, readback, now):
    """Validate a read-only transition without releasing or deleting its old link."""
    def require(ok, reason):
        if not ok:
            raise ValueError(reason)

    def identity(value):
        return isinstance(value, str) and re.fullmatch(r"[a-z0-9]{6,32}", value)

    require(identity(link_id) and (previous_id is None or identity(previous_id) and previous_id != link_id),
            "vpc-link-id")
    require(isinstance(readback, dict) and set(readback) == {
        "id", "target", "status", "observed_at", "previous"
    }, "vpc-link-readback")
    observed = readback["observed_at"]
    require(isinstance(now, datetime) and now.utcoffset() is not None
            and isinstance(observed, datetime) and observed.utcoffset() is not None
            and timedelta(0) <= now - observed <= timedelta(minutes=30), "vpc-link-readback-stale")
    require(readback["id"] == link_id and readback["target"] == target, "vpc-link-binding")
    previous = readback["previous"]
    if previous_id is not None:
        require(previous == {"id": previous_id, "retained": True, "delete_requested": False}
                and previous.get("retained") is True and previous.get("delete_requested") is False,
                "vpc-link-previous-retention")
    else:
        require(previous is None, "vpc-link-unexpected-previous")
    if readback["status"] in ("PENDING", "FAILED", "DELETING", "INACTIVE"):
        return {"status": "BLOCKED", "action": "NONE"}
    require(readback["status"] == "AVAILABLE", "vpc-link-status")
    return {"status": "VERIFIED_OFFLINE", "action": "NONE"}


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


    def test_IX_02_SC_05_AUD81_retains_old_link_and_refuses_inactive(self):
        now = datetime.fromisoformat("2026-12-02T15:30:00Z")
        target = "arn:aws:elasticloadbalancing:ca-central-1:000000000000:loadbalancer/net/draft/0123456789abcdef"
        old = {"id": "linkold", "retained": True, "delete_requested": False}
        bound = {"id": "linknew", "target": target, "observed_at": now, "status": "AVAILABLE", "previous": old}

        def bind(readback):
            return review_vpc_link_binding(link_id="linknew", target=target, previous_id="linkold",
                                           readback=readback, now=now)

        self.assertEqual(bind(bound), {"status": "VERIFIED_OFFLINE", "action": "NONE"})
        for status in ("PENDING", "FAILED", "DELETING", "INACTIVE"):
            self.assertEqual(bind(bound | {"status": status}), {"status": "BLOCKED", "action": "NONE"})
        for readback, message in (
            (bound | {"id": "linkold"}, "vpc-link-binding"),
            (bound | {"target": target + "0"}, "vpc-link-binding"),
            (bound | {"previous": None}, "previous-retention"),
            (bound | {"previous": old | {"delete_requested": True}}, "previous-retention"),
            (bound | {"observed_at": now - timedelta(minutes=31)}, "readback-stale"),
        ):
            with self.subTest(message=message), self.assertRaisesRegex(ValueError, message):
                bind(readback)
