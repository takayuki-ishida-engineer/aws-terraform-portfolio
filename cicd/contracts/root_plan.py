"""Order, backend, State key and allowed operation of every root, derived from the two catalogs (G3-012, X17).

The operator scripts keep their fixed table of the seven legacy roots. This derivation shows that the table agrees with
the catalogs, gives the order for all other roots, and answers for an unknown root with a refusal. It starts nothing.
"""
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[2]
CATALOG, EDGES = "scripts/local-workflow/root_catalog.json", "infra/catalog/dependencies.json"
DIRECTORIES = "infra/catalog/directories.json"


class PlanError(ValueError):
    """The root or the order is not defined."""


def load(root=ROOT):
    root = Path(root)
    return tuple(json.loads((root / path).read_text(encoding="utf-8")) for path in (CATALOG, EDGES, DIRECTORIES))


def ranked(before, reason):
    """Names so that everything a name needs stands before it. Equal ranks are sorted by name, a cycle is refused."""
    order = []
    while before:
        ready = sorted(name for name, needs in before.items() if not needs)
        if not ready:
            raise PlanError(reason + ":" + ",".join(sorted(before)))
        order += ready
        before = {name: needs - set(ready) for name, needs in before.items() if name not in ready}
    return order


def phase_order(edges, phases):
    before = {phase: set() for phase in phases}
    for edge in edges:
        if edge["graph"] == "deploy" and edge["producer"] in before and edge["consumer"] in before:
            before[edge["consumer"]].add(edge["producer"])
    return ranked(before, "cycle")


def operation(row):
    """operator: the scripts of the workstation. mock: offline plan only."""
    return "operator" if row["legacy"] else "mock"


def plans(catalog, edges, directories):
    phases = {row["root_id"]: row["phases"] for row in directories["roots"]}
    order = phase_order(edges["phase_edges"], {f"{name}:{phase}" for name, listed in phases.items() for phase in listed})
    result = {}
    for row in catalog["roots"]:
        name = row["root_id"]
        own = [phase for phase in order if phase.split(":")[0] == name]
        needs = sorted({edge["producer"] for edge in edges["phase_edges"] if edge["consumer"] in own and edge["producer"] not in own})
        result[name] = {"path": row["dev_path"], "operation": operation(row), "backend_modes": row["backend_modes"], "state_key": row["s3_key_template"],
                        "phases": own, "needs": needs}
    return result, order


def known(result, names):
    unknown = sorted(set(names) - set(result))
    if unknown:
        raise PlanError("unknown_root:" + ",".join(unknown))


def deploy(result, names):
    """Order of whole roots; the teardown is exactly the reverse. Roots that wait for a phase of each other (network and
    network-protection) have no order as whole roots. Then only the phase order holds."""
    known(result, names)
    return ranked({name: ({need.split(":")[0] for need in result[name]["needs"]} & set(names)) - {name} for name in names}, "needs_phase_order")


def violations(result, order):
    """Pairs of a written order in which a root stands before something it needs."""
    known(result, order)
    return [f"{name} before {need}" for index, name in enumerate(order)
            for need in sorted({item.split(":")[0] for item in result[name]["needs"]}) if need in order[index + 1:]]


def state_key(result, name, scope):
    """State key of one root. A root with a local backend only has none, and a foreign or missing scope is refused."""
    if name not in result:
        raise PlanError("unknown_root:" + name)
    row = result[name]
    if "S3" not in row["backend_modes"] or row["state_key"] is None:
        raise PlanError("local_state_only:" + name)
    if set(scope) != {"project", "environment", "region"} or not all(re.fullmatch(r"[a-z0-9-]+", str(value)) for value in scope.values()):
        raise PlanError("scope")
    return row["state_key"].format(**scope)


if __name__ == "__main__":
    rows, phases_in_order = plans(*load())
    for phase in phases_in_order:
        row = rows[phase.split(":")[0]]
        print(json.dumps({"phase": phase, "operation": row["operation"], "backend_modes": row["backend_modes"]}))
