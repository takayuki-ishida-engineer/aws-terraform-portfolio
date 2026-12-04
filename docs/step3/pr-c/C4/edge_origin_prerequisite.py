"""Validate the observed REST edge configuration before publishing a route."""
from dataclasses import dataclass
from hashlib import sha256
import re

from integration_catalog import strict_json


CACHE_POLICY = "4135ea2d-6df8-44a3-9df3-4b5a84be39ad"
ORIGIN_POLICY = "b689b0a8-53d0-40ab-baf2-68738e2966ac"
ERROR_CODES = (400, 403, 404, 405, 414, 416, 500, 501, 502, 503, 504)
DOMAIN = re.compile(r"[a-z0-9-]+(?:\.[a-z0-9-]+)+")
WAF = {
    "REST_REGIONAL": {"REST_REGIONAL"}, "CLOUDFRONT": {"CLOUDFRONT"},
    "BOTH": {"REST_REGIONAL", "CLOUDFRONT"}, "DISABLED": set(),
}


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


@dataclass(frozen=True)
class EdgeRoute:
    viewer: str
    origin: str
    client_certificate_arn: str


@dataclass(frozen=True)
class OriginTransport:
    """Evidence from the transport verifier, independent of peer-supplied HTTP headers."""

    host: str
    server_name: str
    certificate_arn: str
    verified: bool


def review_edge(raw, *, expected_digest, scope, route, rest_api_id, stage_name, distribution_id, waf_target):
    require(isinstance(raw, bytes) and len(raw) <= 65536 and sha256(raw).hexdigest() == expected_digest,
            "edge-readback-digest")
    data = strict_json(raw.decode())
    require(isinstance(data, dict) and set(data) == {"scope", "viewer", "origin", "cache", "rest", "http", "waf"},
            "edge-readback-shape")
    require(scope == data["scope"] and isinstance(route, EdgeRoute) and route.origin != route.viewer
            and all(isinstance(host, str) and DOMAIN.fullmatch(host) for host in (route.origin, route.viewer)),
            "edge-scope")
    account, region = scope["account_id"], scope["region"]
    require(isinstance(route.client_certificate_arn, str)
            and re.fullmatch(rf"arn:aws:acm:us-east-1:{re.escape(account)}:certificate/[0-9a-f]{{8}}-(?:[0-9a-f]{{4}}-){{3}}[0-9a-f]{{12}}",
                             route.client_certificate_arn), "edge-origin-client-certificate")
    require(data["viewer"] == {"hostname": route.viewer, "https_only": True, "host_enforced": True}
            and data["viewer"]["https_only"] is True and data["viewer"]["host_enforced"] is True, "edge-viewer")
    require(data["origin"] == {"hostname": route.origin, "sni": route.origin, "https_only": True,
                               "mtls_required": True, "client_certificate_arn": route.client_certificate_arn}
            and data["origin"]["https_only"] is True and data["origin"]["mtls_required"] is True,
            "edge-origin-transport")
    cache = data["cache"]
    ttls = {"min": 0, "default": 0, "max": 0}
    errors = {str(code): 0 for code in ERROR_CODES}
    require(cache == {"cache_policy_id": CACHE_POLICY, "origin_request_policy_id": ORIGIN_POLICY,
                      "ttl": ttls, "error_ttl": errors, "forward_authorization": True, "forward_viewer_host": False}
            and cache["forward_authorization"] is True and cache["forward_viewer_host"] is False
            and all(type(value) is int for values in (cache["ttl"], cache["error_ttl"]) for value in values.values()),
            "edge-cache-or-header")
    require(data["rest"] == {"id": rest_api_id, "stage": stage_name, "disable_execute_api_endpoint": True,
                             "authorization": "COGNITO_USER_POOLS"}
            and data["rest"]["disable_execute_api_endpoint"] is True, "edge-rest-route")
    require(data["http"] == {"authorization": "AWS_IAM", "waf_association": None}, "edge-independent-http-iam")

    require(isinstance(waf_target, str) and waf_target in WAF and isinstance(data["waf"], dict)
            and set(data["waf"]) == WAF[waf_target], "edge-waf-targets")
    for target, association in data["waf"].items():
        if target == "REST_REGIONAL":
            prefix = f"arn:aws:wafv2:{region}:{account}:regional/webacl/"
            expected = ("REGIONAL", f"arn:aws:apigateway:{region}::/restapis/{rest_api_id}/stages/{stage_name}")
            method = "WAF_ASSOCIATE_RESOURCE"
        else:
            prefix = f"arn:aws:wafv2:us-east-1:{account}:global/webacl/"
            expected = ("CLOUDFRONT", f"arn:aws:cloudfront::{account}:distribution/{distribution_id}")
            method = "CLOUDFRONT_WEB_ACL_ID"
        require(isinstance(association, dict) and set(association) == {"scope", "resource_arn", "acl_arn", "method"}
                and (association["scope"], association["resource_arn"]) == expected and association["method"] == method
                and isinstance(association["acl_arn"], str)
                and re.fullmatch(re.escape(prefix) + r"[A-Za-z0-9_-]+/[0-9a-f-]{36}", association["acl_arn"]),
                "edge-waf-association")
    return {"status": "VERIFIED_OFFLINE", "activation": "DRAFT_ONLY", "route": route}


def plan_viewer_request(verified, *, host, headers):
    route = verified["route"]
    require(verified["status"] == "VERIFIED_OFFLINE" and host == route.viewer, "edge-viewer-host")
    auth = [value for key, value in headers if key.casefold() == "authorization"]
    require(len(auth) == 1 and isinstance(auth[0], str) and bool(auth[0].strip()), "edge-authorization-header")
    return {"cache_key": None, "forward_authorization": True, "host": route.origin, "sni": route.origin}


def require_origin_transport(verified, proof):
    route = verified["route"]
    require(verified["status"] == "VERIFIED_OFFLINE" and isinstance(proof, OriginTransport)
            and proof.verified is True and (proof.host, proof.server_name, proof.certificate_arn) ==
            (route.origin, route.origin, route.client_certificate_arn), "edge-direct-origin")
