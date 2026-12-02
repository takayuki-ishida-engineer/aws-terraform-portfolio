from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
try:
    from edge_origin_prerequisite import (CACHE_POLICY, ERROR_CODES, ORIGIN_POLICY, EdgeRoute, OriginTransport,
                                          plan_viewer_request, require_origin_transport, review_edge)
finally:
    sys.path.pop(0)


class EdgeOriginPrerequisite(unittest.TestCase):
    def setUp(self):
        self.scope = {"project": "fixture", "environment": "dev", "partition": "aws",
                      "account_id": "000000000000", "region": "ca-central-1"}
        cert = "arn:aws:acm:us-east-1:000000000000:certificate/11111111-1111-1111-1111-111111111111"
        self.route = EdgeRoute("viewer.fixture.invalid", "origin.fixture.invalid", cert)
        self.readback = {
            "scope": self.scope,
            "viewer": {"hostname": self.route.viewer, "https_only": True, "host_enforced": True},
            "origin": {"hostname": self.route.origin, "sni": self.route.origin, "https_only": True,
                       "mtls_required": True, "client_certificate_arn": cert},
            "cache": {"cache_policy_id": CACHE_POLICY, "origin_request_policy_id": ORIGIN_POLICY,
                      "ttl": {"min": 0, "default": 0, "max": 0},
                      "error_ttl": {str(code): 0 for code in ERROR_CODES}, "forward_authorization": True,
                      "forward_viewer_host": False},
            "rest": {"id": "a1b2c3d4", "stage": "dev", "disable_execute_api_endpoint": True,
                     "authorization": "COGNITO_USER_POOLS"},
            "http": {"authorization": "AWS_IAM", "waf_association": None},
            "waf": {
                "REST_REGIONAL": {"scope": "REGIONAL", "method": "WAF_ASSOCIATE_RESOURCE",
                                  "resource_arn": "arn:aws:apigateway:ca-central-1::/restapis/a1b2c3d4/stages/dev",
                                  "acl_arn": "arn:aws:wafv2:ca-central-1:000000000000:regional/webacl/regional/11111111-1111-1111-1111-111111111111"},
                "CLOUDFRONT": {"scope": "CLOUDFRONT", "method": "CLOUDFRONT_WEB_ACL_ID",
                               "resource_arn": "arn:aws:cloudfront::000000000000:distribution/EFIXTUREID",
                               "acl_arn": "arn:aws:wafv2:us-east-1:000000000000:global/webacl/fixture-dev-global-waf/22222222-2222-2222-2222-222222222222"},
            },
        }

    def review(self, data=None, *, pin=None, waf_target="BOTH"):
        raw = json.dumps(self.readback if data is None else data).encode()
        return review_edge(raw, expected_digest=pin or sha256(raw).hexdigest(), scope=self.scope, route=self.route,
                           rest_api_id="a1b2c3d4", stage_name="dev", distribution_id="EFIXTUREID", waf_target=waf_target)

    def test_IX_02_OP_01_AUD28_no_shared_cache_and_origin_host(self):
        route = self.review()
        for user in ("viewer-a", "viewer-b"):
            plan = plan_viewer_request(route, host=self.route.viewer, headers=[("aUtHoRiZaTiOn", user)])
            self.assertEqual(plan, {"cache_key": None, "forward_authorization": True,
                                    "host": self.route.origin, "sni": self.route.origin})
            self.assertNotIn(user, repr(plan))
        with self.assertRaisesRegex(ValueError, "edge-viewer"):
            self.review(self.readback | {"viewer": self.readback["viewer"] | {"host_enforced": False}})
        with self.assertRaisesRegex(ValueError, "viewer-host"):
            plan_viewer_request(route, host=self.route.origin, headers=[("Authorization", "viewer-a")])
        for headers in ([], [("authorization", "viewer-a"), ("Authorization", "viewer-b")]):
            with self.subTest(headers=headers), self.assertRaisesRegex(ValueError, "authorization-header"):
                plan_viewer_request(route, host=self.route.viewer, headers=headers)

    def test_IX_02_OP_01_AUD28_rejects_cache_error_ttl_and_header_drift(self):
        for change in ({"ttl": {"min": 0, "default": 1, "max": 1}},
                       {"error_ttl": self.readback["cache"]["error_ttl"] | {"403": 1}},
                       {"forward_authorization": False}, {"forward_viewer_host": True}, {"cache_policy_id": "unreviewed"}):
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, "cache-or-header"):
                self.review(self.readback | {"cache": self.readback["cache"] | change})
        with self.assertRaisesRegex(ValueError, "readback-digest"):
            self.review(pin="0"*64)

    def test_IX_02_AUD64_uses_exact_waf_targets_and_preserves_http_iam(self):
        self.assertEqual(self.review()["activation"], "DRAFT_ONLY")
        for target in ("REST_REGIONAL", "CLOUDFRONT"):
            self.assertEqual(self.review(self.readback | {"waf": {target: self.readback["waf"][target]}},
                                         waf_target=target)["status"], "VERIFIED_OFFLINE")
        for target, change in (
            ("REST_REGIONAL", {"resource_arn": "arn:aws:apigateway:ca-central-1::/apis/http123/stages/dev"}),
            ("REST_REGIONAL", {"scope": "CLOUDFRONT"}),
            ("CLOUDFRONT", {"method": "WAF_ASSOCIATE_RESOURCE"}),
            ("CLOUDFRONT", {"acl_arn": self.readback["waf"]["REST_REGIONAL"]["acl_arn"]}),
        ):
            bad = self.readback["waf"] | {target: self.readback["waf"][target] | change}
            with self.subTest(target=target, change=change), self.assertRaisesRegex(ValueError, "waf-association"):
                self.review(self.readback | {"waf": bad})
        with self.assertRaisesRegex(ValueError, "http-iam"):
            self.review(self.readback | {"http": {"authorization": "NONE", "waf_association": None}})
        source = Path(__file__).resolve().parents[4] / "infra/modules/api_gateway_http/main.tf"
        self.assertRegex(source.read_text(), r'authorization_type\s*=\s*"AWS_IAM"')

    def test_IX_02_AUD28_AUD64_rejects_direct_origin_and_wrong_sni(self):
        verified = self.review()
        proof = OriginTransport(self.route.origin, self.route.origin, self.route.client_certificate_arn, True)
        require_origin_transport(verified, proof)
        for bad in (None, replace(proof, verified=False), replace(proof, server_name=self.route.viewer),
                    replace(proof, host=self.route.viewer), replace(proof, certificate_arn="unexpected"),
                    {"host": self.route.origin, "X-Origin-Peer": "CloudFront"}):
            with self.subTest(bad=bad), self.assertRaisesRegex(ValueError, "direct-origin"):
                require_origin_transport(verified, bad)
        with self.assertRaisesRegex(ValueError, "origin-client-certificate"):
            self.route = replace(self.route, client_certificate_arn=self.route.client_certificate_arn.replace("us-east-1", "ca-central-1"))
            self.review()
        self.route = verified["route"]
        with self.assertRaisesRegex(ValueError, "rest-route"):
            self.review(self.readback | {"rest": self.readback["rest"] | {"disable_execute_api_endpoint": False}})
