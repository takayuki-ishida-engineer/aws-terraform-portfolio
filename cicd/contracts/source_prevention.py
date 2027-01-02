"""Offline text rules for the whole PROD source: no creation path may weaken the reviewed preventions.

A rule names the exact place that breaks it. The accepted public entrances and long exceptions are listed here with
their reason, so that a new one needs a reviewed change of this file.
"""
import hashlib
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
UNREVIEWED = "public entrance without a review"
PUBLIC_TYPES = {  # every resource type that can answer the internet, with its reviewed owners
    "aws_cloudfront_distribution": {"infra/modules/api_edge_distribution/main.tf", "infra/modules/cloudfront_distribution/main.tf.json"},
    "aws_api_gateway_rest_api": {"infra/modules/api_gateway_rest/main.tf"},
    "aws_apigatewayv2_api": {"infra/modules/api_gateway_http/main.tf"},
    "aws_cognito_user_pool_domain": {"infra/modules/cognito_auth/main.tf"},
}
# One entrance without a review. It is accepted only while it cannot be created: the digest binds every byte of the module and
# of the file that keeps it closed, nothing else in infra/ names either of them, and the gate refuses every value. A new digest
# does not open it. Only a recorded review, which adds the module to PUBLIC_TYPES, does.
CLOSED_ENTRANCES = {
    "infra/modules/dashboard_sign_in/main.tf#aws_cognito_user_pool_domain.operators": {
        "module": "infra/modules/dashboard_sign_in", "gate": "infra/services/prod/ca-central-1/access/operator-sign-in.tf",
        "variable": "operator_sign_in", "sha256": "17d59efdd5cf15193dfbdee800c394fb0d64a407793a9a768aeb0527fbac7afe"},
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
            found.append((place, UNREVIEWED))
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
    for kind in PUBLIC_TYPES:  # a declaration in a form that BLOCK does not read is no accepted entrance
        written = len(re.findall(rf'^\s*(?:/\*.*?\*/\s*)?resource\s+"?{kind}"?\s', text, re.M))
        if not path.endswith(".tf.json") and written != sum(row[0] == kind for row in BLOCK.findall(text)):
            found.append((f"{path}#{kind}", "declaration not readable"))
    return found


def terraform_files(folder):
    return [path for path in sorted(folder.rglob("*")) if ".terraform" not in path.parts and path.name.endswith((".tf", ".tf.json"))]


def entrance_digest(root, row):
    """SHA-256 over the names and bytes of the module and its gate."""
    total = hashlib.sha256()
    for path in [*terraform_files(Path(root) / row["module"]), Path(root) / row["gate"]]:
        content = path.read_bytes()
        total.update(f"{path.relative_to(root).as_posix()}\0{len(content)}\0".encode() + content)
    return total.hexdigest()


def source_links(root):
    """Links in infra/. `terraform init` links its provider cache below .terraform/providers, which Git never tracks."""
    links = [path.relative_to(root) for path in (root / "infra").rglob("*") if path.is_symlink()]
    return [link for link in links if (".terraform", "providers") not in zip(link.parts[:-1], link.parts[1:-1])]


def closed(root, place):
    """Nothing can create the entrance. Every doubt counts as open."""
    root, row = Path(root), CLOSED_ENTRANCES[place]
    gate, name, variable = root / row["gate"], row["module"].split("/")[-1], row["variable"]
    if not gate.is_file() or source_links(root) or entrance_digest(root, row) != row["sha256"]:
        return False
    for path in terraform_files(root / "infra"):  # callers, and override files of the gate, in every environment
        text = re.sub(r"\\u([0-9a-fA-F]{4})", lambda match: chr(int(match.group(1), 16)), path.read_text(encoding="utf-8"))
        if path != gate and (variable in text or (name in text and root / row["module"] not in path.parents)):
            return False
    text = gate.read_text(encoding="utf-8")
    declared = re.findall(rf'^variable "{variable}" \{{\n(.*?)^\}}', text, re.S | re.M)
    called = re.findall(r'^module "[a-z0-9_]+" \{\n(.*?)^\}', text, re.S | re.M)
    return bool(not re.search(r"/\*|<<", text) and len(declared) == len(called) == 1
                and re.findall(r"^  default +=  *(.*)$", declared[0], re.M) == ["null"]
                and re.search(rf"^  validation \{{\n    condition +=  *var\.{variable} == null\n", declared[0], re.M)
                and re.search(rf"^  for_each +=  *var\.{variable} == null \? \{{\}} : \{{ this = var\.{variable} \}}$", called[0], re.M))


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
    return [(place, reason) for place, reason in found
            if not (reason == UNREVIEWED and place in CLOSED_ENTRANCES and closed(root, place))]


if __name__ == "__main__":
    problems = check(Path(__file__).resolve().parents[2])
    print("\n".join(f"{place}: {reason}" for place, reason in problems) or "ok")
    raise SystemExit(bool(problems))
