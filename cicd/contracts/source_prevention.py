"""Offline text rules for the whole PROD source: no creation path may weaken the reviewed preventions.

A rule names the exact place that breaks it. The accepted public entrances and long exceptions are listed here with
their reason, so that a new one needs a reviewed change of this file.
"""
import json
import re
from pathlib import Path

SCOPES = ("infra/modules", "infra/stacks", "infra/services/prod")
FORBIDDEN_TYPES = {
    "aws_iam_user": "long-term identity", "aws_iam_access_key": "long-term credential", "aws_iam_user_login_profile": "console password",
    "aws_iam_service_specific_credential": "long-term credential", "aws_default_vpc": "unreviewed network", "aws_key_pair": "SSH key",
    "aws_secretsmanager_secret_version": "secret value in State", "aws_lambda_function_url": "unreviewed public entrance",
    "aws_eks_addon.guardduty": "GuardDuty manages its own agent",
}
PUBLIC_TYPES = {  # every resource type that can answer the internet, with its reviewed owners
    "aws_cloudfront_distribution": {"infra/modules/api_edge_distribution/main.tf", "infra/modules/cloudfront_distribution/main.tf.json"},
    "aws_api_gateway_rest_api": {"infra/modules/api_gateway_rest/main.tf"},
    "aws_apigatewayv2_api": {"infra/modules/api_gateway_http/main.tf"},
    "aws_cognito_user_pool_domain": {"infra/modules/cognito_auth/main.tf"},
}
FALSE_ONLY = ("associate_public_ip_address", "map_public_ip_on_launch", "publicly_accessible", "endpoint_public_access")
INSTANCE_TYPES = ("aws_instance", "aws_launch_template")
BLOCK = re.compile(r'^resource "([a-z0-9_]+)" "([a-z0-9_]+)" \{\n(.*?)^\}', re.S | re.M)


def resources(path, text):
    """(type, name, body text) of every resource of one file; JSON bodies are written in attribute form."""
    if path.endswith(".tf.json"):
        for kind, named in json.loads(text).get("resource", {}).items():
            for name, body in named.items():
                yield kind, name, json.dumps(body)
    else:
        yield from BLOCK.findall(text)


def setting(body, name):
    """Literal values of an attribute in HCL or JSON form."""
    return [value.strip().strip('"').rstrip(",") for value in re.findall(rf'(?<![a-z_])"?{name}"?\s*[=:]\s*([^\n,}}]+)', body)]


def terraform(path, text):
    found = []
    for kind, name, body in resources(path, text):
        place = f"{path}#{kind}.{name}"
        if kind in FORBIDDEN_TYPES:
            found.append((place, FORBIDDEN_TYPES[kind]))
        if kind == "aws_eks_addon" and "guardduty" in body:
            found.append((place, FORBIDDEN_TYPES["aws_eks_addon.guardduty"]))
        if kind in PUBLIC_TYPES and path not in PUBLIC_TYPES[kind]:
            found.append((place, "public entrance without a review"))
        for name_ in FALSE_ONLY:
            if any(value not in ("false", "null") and not value.startswith("var.") for value in setting(body, name_)):
                found.append((place, name_ + " must be false"))
        if kind == "aws_msk_cluster" and not re.search(r'public_access"?\s*[=:]?\s*\{\s*"?type"?\s*[=:]\s*"DISABLED"', body):
            found.append((place, "broker public access must be DISABLED"))
        if kind in INSTANCE_TYPES and (setting(body, "http_tokens") != ["required"] or setting(body, "http_put_response_hop_limit") != ["1"]):
            found.append((place, "IMDSv2 with one hop is missing"))
        if kind == "aws_s3_bucket_public_access_block" and any(
                setting(body, key) != ["true"] for key in ("block_public_acls", "block_public_policy", "ignore_public_acls", "restrict_public_buckets")):
            found.append((place, "public access block is incomplete"))
    return found


def node_class(path, document):
    options = document["spec"].get("metadataOptions", {})
    return [] if options.get("httpTokens") == "required" and options.get("httpPutResponseHopLimit") == 1 and document["spec"].get(
        "associatePublicIPAddress") is False else [(path, "IMDSv2 with one hop or a private address is missing")]


def image(path, text):
    return [] if re.search(r'imds_support\s*=\s*"v2\.0"', text) and setting(text, "http_tokens") == ["required"] and setting(
        text, "http_put_response_hop_limit") == ["1"] else [(path, "the image or its builder accepts IMDSv1")]


def check(root):
    root, found = Path(root), []
    for scope in SCOPES:
        for path in sorted((root / scope).rglob("*")):
            if path.is_file() and path.name.endswith((".tf", ".tf.json")) and "tests" not in path.parts:
                found += terraform(str(path.relative_to(root)), path.read_text(encoding="utf-8"))
    for path in sorted((root / "kubernetes/gitops").rglob("ec2nodeclass*.json")):
        text = re.sub(r'"\$\{[a-z0-9_]+\}"', '"x"', path.read_text(encoding="utf-8"))
        found += node_class(str(path.relative_to(root)), json.loads(text))
    for path in sorted((root / "packer").glob("*.pkr.hcl")):
        found += image(str(path.relative_to(root)), path.read_text(encoding="utf-8"))
    return found


if __name__ == "__main__":
    problems = check(Path(__file__).resolve().parents[2])
    print("\n".join(f"{place}: {reason}" for place, reason in problems) or "ok")
    raise SystemExit(bool(problems))
