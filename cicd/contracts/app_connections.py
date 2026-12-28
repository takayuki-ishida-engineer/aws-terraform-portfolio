"""Compare the application manifests with infra/catalog/app-connections.json and with the flow table. Offline text only."""
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[2]
AGENT = "169.254.170.23/32"
IDENTITY = re.compile(r"Pod Identity role of the service account (\S+)")
AGENT_RULE = re.compile(r"^ +- to:\n +- ipBlock:\n +cidr: " + re.escape(AGENT)
                        + r"\n +ports:\n +- protocol: TCP\n +port: 80 *\n?(?= +- to:|\Z)", re.M)


def ports(text):
    return [int(number) for number in re.findall(r"^\s*(?:- )?port: (\d+)\s*$", text, re.M)]


def network_policy(text):
    """(ingress part, egress part) of the first NetworkPolicy in a file."""
    part = next(block for block in text.split("\n---") if re.search(r"^kind: NetworkPolicy$", block, re.M))
    spec = part[part.index("\nspec:"):]
    ingress, egress = spec.find("\n  ingress:"), spec.find("\n  egress:")
    return spec[ingress:egress] if ingress >= 0 else "", spec[egress:] if egress >= 0 else ""


def identity_findings(name, row, outbound, read):
    """A Pod with a Pod Identity role runs under the named account and reaches the agent of its node, on this one port."""
    account = IDENTITY.fullmatch(row["aws_identity"] or "")
    if account is None:
        return [] if row["aws_identity"] is None else [f"{name}: aws_identity"]
    found = []
    if re.findall(r'^\s*serviceAccountName: "?([^"\s]+)"?\s*$', read(row["workload"]), re.M) != [account[1]]:
        found.append(f"{name}: service account")
    if len(AGENT_RULE.findall(outbound)) != 1 or ports(outbound).count(80) != 1:
        found.append(f"{name}: Pod Identity agent")
    if [link["ports"] for link in row["egress"] if link["to"] == "cidr: " + AGENT] != [[80]]:
        found.append(f"{name}: Pod Identity agent in the table")
    return found


def findings(name, row, read, flows):
    found, inbound, outbound = [], *network_policy(read(row["network_policy"]))
    for link in row["callers"] + row["egress"]:
        if link["flow"] not in flows:
            found.append(f"{name}: unknown flow {link['flow']}")
    # A connection that an application may add. No overlay uses it before the application needs it.
    for kind, link in sorted(row.get("optional", {}).items()):
        if link["flow"] not in flows:
            found.append(f"{name}: unknown flow {link['flow']}")
        if link["network_policy"] and ports(network_policy(read(link["network_policy"]))[1]) != link["ports"]:
            found.append(f"{name}: ports of {kind}")
    if sorted(ports(inbound)) != sorted(link["port"] for link in row["callers"]):
        found.append(f"{name}: ingress ports {sorted(ports(inbound))}")
    wanted = sorted(port for link in row["egress"] for port in link["ports"])
    missing = [port for port in wanted if port not in ports(outbound)]
    extra = [port for port in ports(outbound) if port not in wanted + [53, 443, 15012]]
    if missing or extra:
        found.append(f"{name}: egress ports missing {missing} extra {extra}")
    found += identity_findings(name, row, outbound, read)
    if row["route"]:
        mesh = read(row["route"]["file"])
        principals = re.findall(r'^\s*- "(\$\{trust_domain\}/[^"]+)"', mesh, re.M)
        if principals != [link["principal"] for link in row["callers"]]:
            found.append(f"{name}: principals {principals}")
        if f'- "{row["route"]["gateway"]}"' not in mesh or f"number: {row['route']['port']}" not in mesh:
            found.append(f"{name}: route")
        found += [f"{name}: {link['to']}" for link in row["egress"] if link["to"] not in outbound]
        if "ports:\n              - \"%d\"" % row["route"]["port"] not in mesh:
            found.append(f"{name}: authorization port")
    return found


def check(root=ROOT, change=None):
    """`change` maps a path to another text, for the negative tests."""
    data = json.loads((root / "infra/catalog/app-connections.json").read_text(encoding="utf-8"))
    flows = {flow["id"] for flow in json.loads((root / "infra/catalog/network-flows.json").read_text(encoding="utf-8"))["flows"]}

    def read(path):
        return (change or {}).get(path) or (root / path).read_text(encoding="utf-8")
    return [row for name, app in data["apps"].items() for row in findings(name, app, read, flows)]
