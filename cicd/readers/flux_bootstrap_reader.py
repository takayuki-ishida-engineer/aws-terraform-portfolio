"""Read-only Flux protected-bootstrap inventory collector (Batch 11B B7, DUET-11B-203). Not executed here.

Lists every object of the GVKs in selection_contract.FLUX_BOOTSTRAP_GVK that carries the
ownership label, and emits the four inventory documents and the ownership document that
selection_contract._bootstrap_security compares: items of gvk ("<apiVersion>/<kind>"),
namespace (null for cluster scope), name, owner (the ownership label value), uid and
spec_sha256. Grouping: Namespaces -> namespace_inventory; rbac.authorization.k8s.io ->
rbac_inventory; policy.sigstore.dev, policy.cert-manager.io and NetworkPolicy ->
policy_inventory; everything else -> protected_bootstrap.

Only "kubectl get" is called, with the caller's own kubeconfig; nothing is changed. Secret
contents are never hashed: a Secret's spec_sha256 covers its type and key names only.
"""
import argparse
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "promotion"))
import selection_contract as sc  # noqa: E402

READER_ID = re.compile(r"[a-z0-9][a-z0-9-]{2,63}")
LABEL_KEY = re.compile(r"(?:[a-z0-9.-]{1,253}/)?[A-Za-z0-9][A-Za-z0-9._-]{0,62}")
POLICY_GROUPS = ("policy.sigstore.dev", "policy.cert-manager.io")


def kubectl_resource(gvk):
    """kind.version[.group] for kubectl get."""
    api, kind = gvk.rsplit("/", 1)
    group, _, version = api.rpartition("/")
    return kind.lower() + "." + version + ("." + group if group else "")


def category(gvk):
    api, kind = gvk.rsplit("/", 1)
    group = api.rpartition("/")[0]
    if gvk == "v1/Namespace":
        return "namespace_inventory"
    if group == "rbac.authorization.k8s.io":
        return "rbac_inventory"
    if group in POLICY_GROUPS or (group == "networking.k8s.io" and kind == "NetworkPolicy"):
        return "policy_inventory"
    return "protected_bootstrap"


def spec_sha256(gvk, obj):
    if gvk == "v1/Secret":
        body = {"type": obj.get("type"), "keys": sorted(obj.get("data") or {})}
    else:
        body = {k: v for k, v in obj.items() if k not in ("metadata", "status")}
    raw = json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def list_objects(gvk, label_key):
    done = subprocess.run(["kubectl", "get", kubectl_resource(gvk), "--all-namespaces", "-l", label_key,
                           "-o", "json"], capture_output=True, text=True, check=False)
    if done.returncode != 0:
        raise RuntimeError("kubectl get " + gvk + " failed")
    return json.loads(done.stdout).get("items", [])


def collect(label_key):
    inventories = {k: [] for k in ("namespace_inventory", "rbac_inventory", "policy_inventory", "protected_bootstrap")}
    ownership = {}
    for gvk, scope_kind in sorted(sc.FLUX_BOOTSTRAP_GVK.items()):
        for obj in list_objects(gvk, label_key):
            meta = obj["metadata"]
            item = dict(gvk=gvk, namespace=meta.get("namespace") if scope_kind == "namespaced" else None,
                        name=meta["name"], owner=meta["labels"][label_key], uid=meta["uid"],
                        spec_sha256=spec_sha256(gvk, obj))
            identity = sc.digest([item[k] for k in ("gvk", "namespace", "name")])
            if identity in ownership:
                raise ValueError("duplicate object " + gvk + " " + meta["name"])
            ownership[identity] = item
            inventories[category(gvk)].append(item)
    for items in inventories.values():
        items.sort(key=lambda i: (i["gvk"], i["namespace"] or "", i["name"]))
    return {**{k + "_document": v for k, v in inventories.items()}, "ownership_document": ownership}


# 11B B7 | Phase 04: confirm the ownership label key and its owner value on the cluster, and
# that kubectl resolves each kind.version.group of FLUX_BOOTSTRAP_GVK, before registering output.
def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0], allow_abbrev=False)
    parser.add_argument("--reader-id", required=True)
    parser.add_argument("--owner-label", required=True, help="label key whose value names the owner")
    args = parser.parse_args(argv)
    if READER_ID.fullmatch(args.reader_id) is None or LABEL_KEY.fullmatch(args.owner_label) is None:
        parser.error("invalid reader id or label key")
    output = dict(kind="flux-bootstrap-observation", reader_id=args.reader_id, **collect(args.owner_label))
    json.dump(output, sys.stdout, indent=2, sort_keys=True)
    sys.stdout.write("\n")


if __name__ == "__main__":
    main()
