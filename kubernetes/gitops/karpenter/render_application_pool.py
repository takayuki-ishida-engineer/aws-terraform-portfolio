#!/usr/bin/env python3
"""Render the application NodePool and EC2NodeClass templates (pre-implementation).

Offline only: reads the two templates, application-pool.parameters.json and an
operator-supplied bindings JSON file, and prints a Kubernetes v1/List. It never
contacts a cluster or AWS. Unknown or unresolved placeholders fail closed.

Usage: render_application_pool.py <env> <bindings.json>
bindings.json holds project, node_role_name, node_security_group_id,
ami_release_alias and private_subnet_ids (one per zone, in zone order).
"""
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PLACEHOLDER = re.compile(r"\$\{([a-z0-9_]+)\}")
ID_RULES = {
    "project": r"^[a-z][a-z0-9-]{0,18}[a-z0-9]$",
    "node_role_name": r"^[A-Za-z0-9+=,.@_-]{1,64}$",
    "node_security_group_id": r"^sg-([0-9a-f]{8}|[0-9a-f]{17})$",
    "ami_release_alias": r"^v[0-9]{8}$",
}
SUBNET_RULE = r"^subnet-([0-9a-f]{8}|[0-9a-f]{17})$"


def fail(message):
    sys.stderr.write(f"render_application_pool: {message}\n")
    sys.exit(2)


def substitute(node, values):
    if isinstance(node, dict):
        return {substitute(k, values): substitute(v, values) for k, v in node.items()}
    if isinstance(node, list):
        return [substitute(item, values) for item in node]
    if isinstance(node, str):
        def repl(match):
            name = match.group(1)
            if name not in values:
                fail(f"unresolved placeholder {name}")
            return str(values[name])
        return PLACEHOLDER.sub(repl, node)
    return node


def single_zone(nodeclass, nodepool, zones, subnets):
    """Replace the two-zone subnet terms and zone requirement with the actual zones."""
    nodeclass["spec"]["subnetSelectorTerms"] = [{"id": s} for s in subnets]
    for requirement in nodepool["spec"]["template"]["spec"]["requirements"]:
        if requirement["key"] == "topology.kubernetes.io/zone":
            requirement["values"] = list(zones)


def main(argv):
    if len(argv) != 3:
        fail("usage: render_application_pool.py <dev|stg|prod> <bindings.json>")
    env, bindings_path = argv[1], Path(argv[2])
    parameters = json.loads((HERE / "application-pool.parameters.json").read_text())
    if env not in parameters["environments"]:
        fail(f"unknown environment {env}")
    bindings = json.loads(bindings_path.read_text())
    expected = set(ID_RULES) | {"private_subnet_ids"}
    if set(bindings) != expected:
        fail(f"bindings must hold exactly {sorted(expected)}")
    for key, rule in ID_RULES.items():
        if not isinstance(bindings[key], str) or not re.match(rule, bindings[key]):
            fail(f"invalid {key}")
    env_params = parameters["environments"][env]
    zones = env_params["zones"]
    subnets = bindings["private_subnet_ids"]
    if not isinstance(subnets, list) or len(subnets) != len(zones) or len(set(subnets)) != len(subnets):
        fail("private_subnet_ids needs one distinct subnet per configured zone")
    if not all(isinstance(s, str) and re.match(SUBNET_RULE, s) for s in subnets):
        fail("invalid subnet id")

    values = {k: v for k, v in env_params.items() if k != "zones"}
    values.update({k: bindings[k] for k in ID_RULES})
    values["env"] = env
    values["zone_az1"] = zones[0]
    values["zone_az2"] = zones[-1]
    values["private_subnet_id_az1"] = subnets[0]
    values["private_subnet_id_az2"] = subnets[-1]

    nodeclass = substitute(json.loads((HERE / "ec2nodeclass-application.template.json").read_text()), values)
    nodepool = substitute(json.loads((HERE / "nodepool-application.template.json").read_text()), values)
    single_zone(nodeclass, nodepool, zones, subnets)
    rendered = {"apiVersion": "v1", "kind": "List", "items": [nodeclass, nodepool]}
    if PLACEHOLDER.search(json.dumps(rendered)):
        fail("placeholder left after rendering")
    json.dump(rendered, sys.stdout, indent=2, sort_keys=True)
    sys.stdout.write("\n")


if __name__ == "__main__":
    main(sys.argv)
