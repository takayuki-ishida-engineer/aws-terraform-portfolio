#!/usr/bin/env python3
"""Hand root outputs to the roots that consume them (Step 1 item 6).

Workstation only, like run.py. ``network`` reads the applied network root's
``network`` output and writes it as ``network_reference`` into the untracked
``local.auto.tfvars`` of the platform and developer-access roots, replacing an
existing assignment or appending one. The output's scope must name the same
account as each target's ``aws_account_id``. Nothing else in the file changes,
and no AWS API is called beyond what ``terraform output`` needs for the network
root's backend.
"""
import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import preflight  # noqa: E402

TARGETS = ("platform", "developer-access")


def terraform_output(terraform, root, name, env):
    process = subprocess.run([terraform, "-chdir=" + str(root), "output", "-json", name],
                             env=dict(env, AWS_IGNORE_CONFIGURED_ENDPOINT_URLS="true"),
                             capture_output=True, text=True, check=False)
    if process.returncode != 0:
        raise preflight.PreflightError("terraform_output_failed:" + name + " (apply the root first)")
    value = json.loads(process.stdout)
    if not isinstance(value, dict):
        raise preflight.PreflightError("terraform_output_shape:" + name)
    return value


HCL_TOKEN = re.compile(
    r'(?P<space>[ \t\r]+)|(?P<line>\n)|(?P<comment>\#.*|//.*|/\*[\s\S]*?\*/)'
    r'|(?P<quoted>"(?:[^"\\\n]|\\[^\n])*")|(?P<heredoc><<-?[ \t]*[a-zA-Z_][a-zA-Z0-9_-]*[ \t]*\r?\n)'
    r'|(?P<name>[a-zA-Z_][a-zA-Z0-9_-]*)|(?P<punct>[\[\]{}()=])|(?P<other>.)'
)
PAIRS = {"{": "}", "[": "]", "(": ")"}


def hcl_tokens(text):
    """Yield significant lexical tokens without touching comments or quoted data."""
    cursor = 0
    while cursor < len(text):
        match = HCL_TOKEN.match(text, cursor)
        token, kind = match.group(), match.lastgroup
        end = match.end()
        if kind == "heredoc":
            name = re.search(r"[a-zA-Z_][a-zA-Z0-9_-]*", token).group()
            indent = r"[ \t]*" if token.startswith("<<-") else ""
            terminal = re.compile(r"(?m)^" + indent + re.escape(name) + r"[ \t]*\r?$").search(text, end)
            if terminal is None:
                raise preflight.PreflightError("unterminated_handoff_heredoc")
            end = terminal.end()
        elif text.startswith(('/*', '"', '<<'), cursor) and kind == "other":
            raise preflight.PreflightError("malformed_handoff_token")
        if kind not in ("space", "comment"):
            yield kind, token, cursor, end
        cursor = end


def assignment_span(text, key):
    """Locate a supported top-level assignment, keeping other bytes."""
    tokens = list(hcl_tokens(text))
    pending = []
    candidates = []
    for index, (kind, token, start, end) in enumerate(tokens):
        if kind == "punct":
            if token in PAIRS:
                pending.append(PAIRS[token])
            elif token in PAIRS.values():
                if not pending or pending.pop() != token:
                    raise preflight.PreflightError("unbalanced_assignment:" + key)
        if pending or kind != "name" or token != key:
            continue
        if index and tokens[index - 1][0] != "line":
            continue
        if index + 1 < len(tokens) and tokens[index + 1][1] == "=":
            candidates.append((index, start))
    if pending:
        raise preflight.PreflightError("unbalanced_assignment:" + key)
    if len(candidates) > 1:
        raise preflight.PreflightError("duplicate_assignment:" + key)
    if not candidates:
        return None
    index, start = candidates[0]
    value = index + 2
    while value < len(tokens) and tokens[value][0] == "line":
        value += 1
    if value >= len(tokens):
        raise preflight.PreflightError("missing_assignment_value:" + key)
    if tokens[value][1] == "{":
        depth = 1
        value += 1
        while depth:
            kind, token, _, _ = tokens[value]
            if kind == "punct":
                depth += (token == "{") - (token == "}")
            value += 1
    elif tokens[value][1] == "null":
        value += 1
    elif key == "artifact_object_version" and tokens[value][0] == "quoted":
        literal = tokens[value][1]
        if "${" in literal or "%{" in literal:
            raise preflight.PreflightError("unsupported_assignment_value:" + key)
        value += 1
    else:
        raise preflight.PreflightError("unsupported_assignment_value:" + key)
    if value < len(tokens) and tokens[value][0] != "line":
        raise preflight.PreflightError("trailing_assignment_value:" + key)
    return start, tokens[value - 1][3]


def write_assignment(path, key, value, *, preview=None):
    """Use the same assignment parser/renderer for both handoffs. Preview has no file I/O."""
    if preview is None:
        if path.is_symlink() or (path.exists() and not path.is_file()):
            raise preflight.PreflightError("unsafe_assignment_path")
        raw = path.read_bytes() if path.is_file() else None
    else:
        raw = preview
    text = (raw or b"").decode("utf-8")
    newline = "\r\n" if "\r\n" in text else "\n"
    rendered = (key + " = " + json.dumps(value, indent=2, sort_keys=True)).replace("\n", newline)
    span = assignment_span(text, key)
    if span:
        text = text[:span[0]] + rendered + text[span[1]:]
    elif preview is not None:
        text += (("" if text.endswith("\n") or not text else newline) + rendered + newline)
    else:
        text = text.rstrip("\r\n") + (2 * newline if text.strip() else "") + rendered + newline
    new = text.encode("utf-8")
    if preview is not None:
        return new
    _replace_assignment_bytes(path, raw, new)


def _replace_assignment_bytes(path, raw, after, *, mode=None, last_check=None):
    with tempfile.NamedTemporaryFile(mode="wb", dir=path.parent,
                                     prefix=".handoff-", suffix=".tfvars", delete=False) as stream:
        pending = Path(stream.name)
        try:
            if mode is not None:
                os.fchmod(stream.fileno(),mode)
            stream.write(after)
            stream.flush()
            os.fsync(stream.fileno())
        except BaseException:
            pending.unlink(missing_ok=True)
            raise
    try:
        if path.is_symlink() or (path.read_bytes() if path.is_file() else None) != raw:
            raise preflight.PreflightError("assignment_changed_before_replace")
        if last_check is not None:
            last_check()
        os.replace(pending,path)
        if last_check is not None:
            fd = os.open(path.parent,os.O_RDONLY|os.O_DIRECTORY)
            try:
                os.fsync(fd)
            finally:
                os.close(fd)
    finally:
        pending.unlink(missing_ok=True)


def verify_network_versions(v1, v2, binding, expected_binding_digest, observed_state_identity,
                            observed_source_commit, now):
    """Validate the additive v2 witness without changing a legacy v1 consumer.

    State identity and reviewed commit must come from independent trusted
    readback. This comparator alone cannot authorize a live handoff.
    """
    required = {"schema_version", "v1_payload_sha256", "v2_payload_sha256", "deployment_scope",
                "state_identity", "source_commit", "issued_at", "expires_at", "vpc_id",
                "subnet_bindings", "evidence_refs", "readiness"}
    preflight.require(isinstance(binding, dict) and set(binding) == required and
                      type(binding["schema_version"]) is int and binding["schema_version"] == 1,
                      "network_binding_schema")
    preflight.require(preflight.canonical(binding) == expected_binding_digest and binding["readiness"] == "READY",
                      "network_binding_anchor")
    preflight.require(preflight.timestamp(binding["issued_at"]) <= now <= preflight.timestamp(binding["expires_at"]),
                      "network_binding_freshness")
    preflight.require(binding["state_identity"] == observed_state_identity and
                      isinstance(observed_state_identity, dict) and observed_state_identity.get("root") == "network" and
                      binding["source_commit"] == observed_source_commit and
                      re.fullmatch(r"[0-9a-f]{40}", observed_source_commit), "network_binding_origin")
    v1_fields = {"interface_version", "scope", "vpc_id", "vpc_cidr", "private_subnet_ids", "public_subnet_ids",
                 "subnet_azs", "private_route_table_id", "private_route_table_ids_by_az",
                 "private_route_table_ids_by_subnet", "public_route_table_id", "internet_gateway_id",
                 "nat_gateway_ids_by_az", "nat_eips_by_az", "endpoint_ids", "routing_mode"}
    preflight.require(isinstance(v1, dict) and isinstance(v2, dict) and set(v1) == v1_fields and
                      set(v2) == v1_fields | {"subnet_az_ids"} and type(v1["interface_version"]) is int and
                      v1["interface_version"] == 1 and type(v2["interface_version"]) is int and v2["interface_version"] == 2,
                      "network_version_shape")
    preflight.require(preflight.canonical(v1) == binding["v1_payload_sha256"] and
                      preflight.canonical(v2) == binding["v2_payload_sha256"], "network_payload_digest")
    scope = v2["scope"]
    preflight.require(isinstance(scope, dict) and set(scope) == {"project", "environment", "partition", "account_id", "region"} and
                      scope == binding["deployment_scope"] and {k: v for k, v in scope.items() if k != "project"} == v1["scope"] and
                      scope["environment"] == "dev" and scope["partition"] == "aws" and scope["region"] == preflight.REGION,
                      "network_scope_mismatch")
    preflight.require(all(v1[k] == v2[k] for k in v1_fields - {"scope", "interface_version"}) and
                      v1["vpc_id"] == binding["vpc_id"], "network_v1_projection_mismatch")
    subnets = {}
    for tier in ("private", "public"):
        ids, azs, az_ids = v2[tier + "_subnet_ids"], v2["subnet_azs"][tier], v2["subnet_az_ids"][tier]
        preflight.require(isinstance(ids, dict) and set(ids) == set(azs) == set(az_ids), "network_subnet_inventory")
        for key, subnet_id in ids.items():
            preflight.require(key not in subnets and re.fullmatch(r"subnet-(?:[0-9a-f]{8}|[0-9a-f]{17})", subnet_id) and
                              re.fullmatch(re.escape(scope["region"]) + r"[a-z]", azs[key]) and
                              re.fullmatch(r"[a-z]{3,4}[0-9]-az[0-9]", az_ids[key]), "network_subnet_identity")
            route = v2["private_route_table_ids_by_subnet"].get(key) if tier == "private" else v2["public_route_table_id"]
            subnets[key] = {"tier": tier, "subnet_id": subnet_id, "az_name": azs[key],
                            "az_id": az_ids[key], "route_table_id": route}
    preflight.require(bool(subnets) and subnets == binding["subnet_bindings"], "network_subnet_binding")
    preflight.require(isinstance(binding["evidence_refs"], list) and bool(binding["evidence_refs"]) and
                      all(isinstance(x, str) and re.fullmatch(r"EV-[A-Z0-9-]{3,60}", x) for x in binding["evidence_refs"]),
                      "network_evidence_refs")
    return "NETWORK_V1_V2_COMPARISON_PASS_ONLY"


def read_network_version_pair(terraform, services, env, binding, expected_binding_digest, now):
    """Derive both readbacks from the trusted producer, never from caller claims."""
    preflight.require(not preflight.automation_refusal(env), "live_handoff_refused")
    root = preflight.root_directory("network", services)
    env = preflight.terraform_environment(root, env)
    before = preflight.trusted_network_origin(root, terraform, env)
    v1 = terraform_output(terraform, root, "network", env)
    v2 = terraform_output(terraform, root, "network_v2", env)
    after = preflight.trusted_network_origin(root, terraform, env)
    preflight.require(before == after, "network_origin_changed")
    state, commit, _, identity, _, _ = before
    preflight.require(isinstance(v2.get("scope"), dict) and all(v2["scope"].get(k) == v for k, v in identity.items()),
                      "network_origin_scope")
    return verify_network_versions(v1, v2, binding, expected_binding_digest, state, commit, now)


def handoff_network(terraform="terraform", services=preflight.SERVICES, env=None, out=print):
    environment = dict(os.environ if env is None else env)
    refusal = preflight.automation_refusal(environment)
    if refusal:
        out("Refused (" + refusal + "): hand-off runs only on the operator's workstation.")
        return 1
    source = preflight.root_directory("network", services)
    network = terraform_output(terraform, source, "network", preflight.terraform_environment(source, environment))
    scope = network.get("scope")
    if (type(network.get("interface_version")) is not int or network["interface_version"] != 1 or
            not isinstance(scope, dict) or set(scope) != {"account_id", "environment", "partition", "region"} or
            scope["environment"] != "dev" or scope["partition"] != "aws" or scope["region"] != preflight.REGION or
            not isinstance(scope["account_id"], str) or not re.fullmatch(r"[0-9]{12}", scope["account_id"]) or
            scope["account_id"] in preflight.PLACEHOLDER_ACCOUNTS or network.get("routing_mode") != "per_az"):
        out("Refused: legacy network v1 scope or interface mismatch; v2 requires separate binding.")
        return 1
    account = scope["account_id"]
    # Check every target before writing any, so a refusal leaves all files unchanged.
    for name in TARGETS:
        root = preflight.root_directory(name, services)
        local = root / preflight.LOCAL_FILE
        findings = preflight.local_file_findings(name, root) if local.is_file() else ["local_tfvars_missing"]
        findings = [f for f in findings if not f.startswith("local_value_missing:")]
        if findings:
            out("Refused for " + name + ": " + ", ".join(findings) + " (copy local.auto.tfvars.example first)")
            return 1
        if preflight.local_value(root, "aws_account_id") != account:
            out("Refused for " + name + ": the network output belongs to another account than aws_account_id")
            return 1
    # Detect duplicate legacy assignments in both targets before writing either.
    for name in TARGETS:
        local = preflight.root_directory(name, services) / preflight.LOCAL_FILE
        if local.is_symlink():
            raise preflight.PreflightError("unsafe_assignment_path")
        assignment_span(local.read_text(encoding="utf-8"), "network_reference")
    for name in TARGETS:
        local = preflight.root_directory(name, services) / preflight.LOCAL_FILE
        write_assignment(local, "network_reference", network)
        out("Wrote network_reference to " + str(local))
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("source", choices=["network"])
    parser.add_argument("--terraform", default="terraform")
    args = parser.parse_args(argv)
    try:
        return handoff_network(args.terraform)
    except (preflight.PreflightError, json.JSONDecodeError, OSError) as error:
        print("Stopped: " + str(error), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
