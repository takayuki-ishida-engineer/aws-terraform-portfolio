"""Compare an add-on with its contract (kubernetes/addons/contracts.json). Offline: JSON in, findings out, exit code 3.

  addon_contract.py rendered <add-on> <manifests.json> <ECR host>   reviewed render of the locked chart, before it is committed
  addon_contract.py ready <add-on> <readback.json>                  cluster readback, before the next step of a bootstrap
  addon_contract.py leftovers <readback.json>                       after the removal of the Argo CD capability

Rendered: no hook, only images of the private registry with a digest, no forbidden text, custom resource definitions only in
their own bundle, no write rights outside the own namespace, leases by exact name, verified TLS between API server, metrics
server and kubelet. The registry comes from the caller, never from the file under review. Ready: anything unknown or unread
is not ready. Leftovers: a deleted capability is no clean removal while an Application, a finalizer or a resource of the
project is left (delete_propagation_policy RETAIN). While the capability is not deleted, or its state is unknown, this is a
finding too. A check before its deletion therefore expects exactly capability_not_deleted and its access entry.
"""
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[2]
CONTRACTS = json.loads((ROOT / "kubernetes/addons/contracts.json").read_text(encoding="utf-8"))
REGISTRY = json.loads((ROOT / "kubernetes/images.lock.json").read_text(encoding="utf-8"))["registry"]["host"]
PRIVATE = re.compile("[0-9]{12}".join(map(re.escape, REGISTRY.split("${account_id}"))))
WRITES = {"create", "delete", "deletecollection", "patch", "update", "*"}


def pod_specs(item):
    spec = item.get("spec", {})
    if item["kind"] == "Pod":
        yield spec
    for path in (("template", "spec"), ("jobTemplate", "spec", "template", "spec")):
        inner = spec
        for name in path:
            inner = inner.get(name, {}) if isinstance(inner, dict) else {}
        if inner:
            yield inner


def rendered(name, items, registry):
    contract, found = CONTRACTS["addons"][name], []
    own = contract["namespace"]
    if not PRIVATE.fullmatch(registry):
        raise ValueError("registry: the host of the private registry is needed")
    for item in items:
        label = f"{item['kind']}/{item['metadata']['name']}"
        if any(key.startswith("helm.sh/hook") for key in item["metadata"].get("annotations", {})):
            found.append("hook:" + label)
        if item["kind"] == "CustomResourceDefinition":
            found.append("definition_outside_its_bundle:" + label)
        if item["kind"] == "Namespace":
            found.append("namespace_belongs_to_the_bootstrap:" + label)
        for spec in pod_specs(item):
            for container in spec.get("containers", []) + spec.get("initContainers", []):
                if not (container["image"].startswith(registry + "/") and re.search(r"@sha256:[0-9a-f]{64}$", container["image"])):
                    found.append("image:" + container["image"])
        if item["kind"] == "ClusterRole" or (item["kind"] == "Role" and item["metadata"].get("namespace") != own):
            for rule in item.get("rules", []):
                writes = WRITES & set(rule["verbs"])
                if writes and ({"secrets", "*", "pods/exec"} & set(rule.get("resources", [])) or "leases" in rule.get("resources", []) or item["kind"] == "Role"):
                    found.append("wide_write:" + label)
        if item["kind"] == "Role" and any("leases" in rule.get("resources", []) and WRITES & set(rule["verbs"]) - {"create"} and not set(rule.get("resourceNames", ["?"])) <= set(contract["leases"]) for rule in item.get("rules", [])):
            found.append("unnamed_lease:" + label)
        if item["kind"] == "APIService" and (item["spec"].get("insecureSkipTLSVerify") or not item["spec"].get("caBundle") or item["metadata"]["name"] != contract.get("api_service")):
            found.append("api_service:" + label)
    text = json.dumps(items)
    found += ["forbidden_text:" + word for word in CONTRACTS["forbidden_text"] if word in text]
    return sorted(set(found))


def ready(name, state):
    """`state` is the readback: definitions {name: Established}, deployments {name: [ready, wanted]}, endpoints {service: count}, claims {name: {...}}."""
    contract, found = CONTRACTS["addons"][name], []
    found += ["definition:" + row for row in contract["definitions"] if state.get("definitions", {}).get(row) is not True]
    for kind in ("deployments", "daemonsets"):
        for row in contract["ready"].get(kind, []):
            have, want = (state.get(kind, {}).get(row) or [0, None])[:2]
            if type(want) is not int or want < 1 or have != want:
                found.append(kind + ":" + row)
    found += ["webhook:" + row for row in contract["ready"]["webhooks"] if not state.get("endpoints", {}).get(row)]
    for claim in contract.get("volumes", {}).get("claims", []):
        row = state.get("claims", {}).get(claim, {})
        if row.get("phase") != "Bound" or not str(row.get("class")).endswith(contract["volumes"]["class_suffix"]) or not row.get("key_matches") or row.get("zone") not in row.get("node_zones", []):
            found.append("claim:" + claim)
    if "api_service" in contract and state.get("api_services", {}).get(contract["api_service"]) is not True:
        found.append("api_service:" + contract["api_service"])
    return found


def leftovers(state):
    needed = {"applications", "projects", "resources", "capability", "access_entry"}
    if set(state) != needed:
        return ["readback_incomplete"]
    found = ["application:" + row for row in state["applications"]] + ["project:" + row for row in state["projects"]] + ["resource:" + row for row in state["resources"]]
    if found and state["capability"] == "DELETED":
        found.append("capability_deleted_before_the_cleanup")
    if state["capability"] != "DELETED":
        found.append("capability_not_deleted")
    if state["access_entry"] is not None:
        found.append("access_entry_of_the_capability")
    return found


def main(arguments):
    kind, *rest = arguments
    if kind == "leftovers":
        found = leftovers(json.loads(Path(rest[0]).read_text(encoding="utf-8")))
    else:
        data = json.loads(Path(rest[1]).read_text(encoding="utf-8"))
        found = rendered(rest[0], data["items"], rest[2]) if kind == "rendered" else ready(rest[0], data)
    print(json.dumps({"check": kind, "findings": found}, indent=1))
    return 3 if found else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
