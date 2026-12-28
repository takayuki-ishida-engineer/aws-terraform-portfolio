"""Static IPv4 budget of the PROD subnets (AUD-85): shares, network plan, modules and the Karpenter pool must agree.

The table infra/catalog/address-budget.json is a plan. The free addresses of a subnet are read back before a change.
    python3 cicd/contracts/address_budget.py
"""
import json
import math
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[2]
TABLE = "infra/catalog/address-budget.json"
NETWORK = "infra/services/prod/ca-central-1/network/outputs.tf"
POOL = "kubernetes/gitops/karpenter/"
PHASES = {"normal", "update", "recovery", "scale"}
ROW = {"tier", "root", "module", "part", "addresses", "basis", "source"}
SUBNET = re.compile(r'"?(?:subnet_ids?|subnets|vpc_zone_identifier|client_subnets|db_subnet_group_name)"?\s*[=:]')
RESOURCE = re.compile(r'(?m)^resource "aws_|"aws_[a-z0-9_]+": \{')


def load(root=ROOT):
    return json.loads((Path(root) / TABLE).read_text(encoding="utf-8"))


def placed(root=ROOT):
    """Modules that pass a subnet to an AWS resource."""
    found = set()
    for path in sorted((Path(root) / "infra/modules").glob("*/**/*.tf*")):
        parts = path.relative_to(Path(root) / "infra/modules").parts
        if "tests" in parts or not path.name.endswith((".tf", ".tf.json")):
            continue
        text = path.read_text(encoding="utf-8")
        start = RESOURCE.search(text)
        if start and SUBNET.search(text, start.start()):
            found.add(parts[0])
    return found


def planned(root=ROOT):
    """Tier to peak and free reserve as the PROD network root fixes them."""
    block = re.search(r"prod_budget = \{(.*?)\n  \}", (Path(root) / NETWORK).read_text(encoding="utf-8"), re.S)[1]
    return {tier: (int(peak), int(free)) for tier, peak, free in re.findall(r"([a-z]+)\s*= \[(\d+), (\d+)\]", block)}


def total(table, tier, phase):
    return sum(row["addresses"][phase] for row in table["rows"] if row["tier"] == tier) + table["tiers"][tier]["external_ipv4"]


def share(table, tier, root):
    return max(sum(row["addresses"][phase] for row in table["rows"] if (row["tier"], row["root"]) == (tier, root)) for phase in PHASES)


def pool_nodes(parameters):
    """Most nodes per zone that the Karpenter limits allow. The smallest accepted instance decides."""
    smallest = int(parameters["instance_cpu_above"]) + 1
    return math.ceil(math.ceil(int(parameters["cpu_limit"]) / smallest) / len(parameters["zones"]))


def check(table, root=ROOT):
    problems = []
    roots = Path(root) / "infra/services/prod/ca-central-1"
    if table["schema"] != "address-budget-v1" or table["status"] != "PLANNING_ONLY" or set(table["phases"]) != PHASES:
        problems.append("table: schema, status or phases")
    if {tier: (row["peak_ipv4"], row["free_ipv4"]) for tier, row in table["tiers"].items()} != planned(root):
        problems.append("tiers: other peak or reserve than the network root")
    for row in table["rows"]:
        place = f"{row.get('root')}/{row.get('module')}"
        if set(row) != ROW or set(row["addresses"]) != PHASES or not all(type(n) is int and n >= 0 for n in row["addresses"].values()):
            return [*problems, place + ": fields"]
        if not (roots / row["root"]).is_dir() or (row["module"] != "kubernetes" and not (Path(root) / "infra/modules" / row["module"]).is_dir()):
            problems.append(place + ": unknown root or module")
        if row["basis"] not in ("documented", "assumption") or (row["basis"] == "documented") != row["source"].startswith("https://docs.aws.amazon.com/"):
            problems.append(place + ": basis")
    problems += [f"{tier}: {phase} needs more than the planned peak" for tier, row in table["tiers"].items() for phase in sorted(PHASES)
                 if total(table, tier, phase) > row["peak_ipv4"]]
    known, outside, used = {row["module"] for row in table["rows"]} - {"kubernetes"}, set(table["outside"]), placed(root)
    problems += [f"{name}: in the table and outside" for name in sorted(known & outside)]
    problems += [f"{name}: takes addresses without a share" for name in sorted(used - known - outside)]
    problems += [f"{name}: no longer takes addresses" for name in sorted((known | outside) - used)]
    parameters = json.loads((Path(root) / POOL / "application-pool.parameters.json").read_text(encoding="utf-8"))["environments"]["prod"]
    nodes = [row for row in table["rows"] if (row["root"], row["module"]) == ("platform-addons", "eks_zonal_node_groups")]
    if len(nodes) != 1 or pool_nodes(parameters) * table["rules"]["node_ipv4"] > nodes[0]["addresses"]["scale"]:
        problems.append("karpenter: the limits of the pool allow more nodes than the share")
    return problems


if __name__ == "__main__":
    found = check(load())
    print("\n".join(found) or "ok")
    raise SystemExit(bool(found))
