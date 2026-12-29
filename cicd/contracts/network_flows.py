"""Compare every PROD security group rule and NetworkPolicy with infra/catalog/network-flows.json. Offline text only.

A rule without a flow is an unreviewed path. A flow without its rule is a stale review. Both fail.
A NetworkPolicy alone opens nothing between two nodes: every flow names its own rules, rules that another flow owns
("shared"), or the reason why it needs none ("no_rule").
An address-open HTTPS rule (0.0.0.0/0) is accepted only on the inspected-egress path. Any other open rule fails.
"""
import json
import re
from pathlib import Path

CATALOG = "infra/catalog/network-flows.json"
FIELDS = {"id", "source", "destination", "ports", "protocols", "path", "dns", "authentication", "rules", "policies"}
OPTIONAL = {"note", "shared", "no_rule"}
NO_RULE = {"no connection", "same node"}
RULE = re.compile(r'^resource "aws_vpc_security_group_(ingress|egress)_rule" "([a-z0-9_]+)" \{\n(.*?)^\}', re.S | re.M)
LEGACY = re.compile(r'^resource "aws_security_group_rule"|^\s*(?:ingress|egress)\s*(?:=\s*\[|\{)', re.M)
SCOPES = ("infra/modules", "infra/services/prod")


class FlowError(ValueError):
    pass


def need(condition, message):
    if not condition:
        raise FlowError(message)


def load(text):
    document = json.loads(text)
    need(set(document) == {"schema", "status", "note", "paths", "flows"} and document["schema"] == "network-flows-v1",
         "catalog_shape")
    ids = [flow["id"] for flow in document["flows"]]
    need(len(ids) == len(set(ids)), "duplicate_flow")
    for flow in document["flows"]:
        need(FIELDS <= set(flow) <= FIELDS | OPTIONAL, "flow_fields:" + str(flow.get("id")))
        need(flow["path"] in document["paths"], "unknown_path:" + flow["id"])
        shared, reason = flow.get("shared", []), flow.get("no_rule")
        need(flow["rules"] or flow["policies"] or shared, "flow_without_source:" + flow["id"])
        need(bool(flow["rules"] or shared) != (reason is not None), "flow_without_rule_or_reason:" + flow["id"])
        need(reason is None or reason in NO_RULE and (reason != "no connection" or flow["ports"] == []), "no_rule_reason:" + flow["id"])
        need(all(flow[key] for key in ("source", "destination", "dns", "authentication")), "empty_field:" + flow["id"])
    return document


def table_rows(path, text, body):
    """{row: port} of the port table behind for_each = local.workload_<name>_rules, or None for any other rule."""
    source = re.search(r"^  for_each +=.*\blocal\.(workload_[a-z]+)_rules$", body, re.M)
    if source is None:
        return None
    table = re.search(rf"^  {source[1]}_table = \{{\n(.*?)^  \}}", text, re.S | re.M)
    need(table is not None, "rule_table:" + path)
    rows = [re.fullmatch(r"    ([a-z_]+) += \{ port = (\d+), use = [a-z_.| ]+ \}", line) for line in table[1].splitlines()]
    need(rows and all(rows) and all(len({row[group] for row in rows}) == len(rows) for group in (1, 2)), "rule_table:" + path)
    return {row[1]: int(row[2]) for row in rows}


def terraform_rules(files):
    """{path#direction.name: body} of the standalone rule resources; other rule forms are refused.
    A rule over a port table counts once per row, as path#direction.name[row]."""
    found = {}
    for path, text in files.items():
        if path.endswith(".tf.json"):
            resources = json.loads(text).get("resource", {})
            need("aws_security_group_rule" not in resources
                 and not any("ingress" in body or "egress" in body for body in resources.get("aws_security_group", {}).values()),
                 "unsupported_rule_form:" + path)
            for direction in ("ingress", "egress"):
                for name, body in resources.get(f"aws_vpc_security_group_{direction}_rule", {}).items():
                    found[f"{path}#{direction}.{name}"] = json.dumps(body)
            continue
        groups = re.findall(r'^resource "aws_security_group" "[a-z0-9_]+" \{\n(.*?)^\}', text, re.S | re.M)
        need(not any(LEGACY.search(body) for body in groups) and 'resource "aws_security_group_rule"' not in text,
             "unsupported_rule_form:" + path)
        for direction, name, body in RULE.findall(text):
            rows = table_rows(path, text, body)
            if rows is None:
                found[f"{path}#{direction}.{name}"] = body
            else:
                found |= {f"{path}#{direction}.{name}[{row}]": f"{body}  table_port = {port}\n" for row, port in rows.items()}
    return found


def compare(document, rules, policies):
    """Refuse missing, stale and unexpectedly open entries. Returns the counts."""
    named = [rule for flow in document["flows"] for rule in flow["rules"]]
    need(len(named) == len(set(named)), "rule_in_two_flows:" + ",".join(sorted({r for r in named if named.count(r) > 1})))
    need(set(rules) <= set(named), "rule_without_flow:" + ",".join(sorted(set(rules) - set(named))))
    need(set(named) <= set(rules), "flow_without_rule:" + ",".join(sorted(set(named) - set(rules))))
    for flow in document["flows"]:
        shared = flow.get("shared", [])
        need(set(shared) <= set(rules) - set(flow["rules"]), "shared_rule_missing:" + flow["id"])
        for rule in flow["rules"] + shared:
            port = re.search(r"^  table_port = (\d+)$", rules[rule], re.M)
            need(port is None or int(port[1]) in flow["ports"], "port_difference:" + flow["id"])
            twin = rule.replace("#egress.", "#ingress.") if "#egress." in rule else rule.replace("#ingress.", "#egress.")
            need(port is None or twin in flow["rules"] + shared, "rule_without_counterpart:" + rule)
    listed = {policy for flow in document["flows"] for policy in flow["policies"]}
    need(policies == listed, "policy_difference:" + ",".join(sorted(policies ^ listed)))
    path_of = {rule: flow["path"] for flow in document["flows"] for rule in flow["rules"]}
    for rule, body in rules.items():
        if re.search(r"(?<![0-9.])0\.0\.0\.0/0|::/0", body):
            need("#egress." in rule and path_of[rule] == "inspected-egress" and re.search(r"from_port\"?\s*[=:]\s*443\b", body),
                 "open_rule:" + rule)
        need(not re.search(r'ip_protocol"?\s*[=:]\s*"-1"', body), "all_protocols:" + rule)
    return {"flows": len(document["flows"]), "rules": len(rules), "policies": len(policies)}


def source(root):
    root = Path(root)
    files = {str(path.relative_to(root)): path.read_text(encoding="utf-8")
             for scope in SCOPES for path in sorted((root / scope).rglob("*"))
             if path.is_file() and path.name.endswith((".tf", ".tf.json")) and "tests" not in path.parts}
    policies = {str(path.relative_to(root)) for path in sorted((root / "kubernetes").rglob("*.y*ml"))
                if "generated" not in path.parts and re.search(r"^kind: NetworkPolicy$", path.read_text(encoding="utf-8"), re.M)}
    return files, policies


def check(root):
    files, policies = source(root)
    return compare(load((Path(root) / CATALOG).read_text(encoding="utf-8")), terraform_rules(files), policies)


if __name__ == "__main__":
    print(json.dumps(check(Path(__file__).resolve().parents[2]), sort_keys=True))
