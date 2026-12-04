"""Render C3 workload manifests offline. The protected bootstrap owns registration."""

import argparse
import json
from pathlib import Path
import re
import runpy
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[2]
INVENTORY = ROOT / "kubernetes/platform-bootstrap/inventory.json"


def dns_label(value):
    return re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", value) is not None


def https_location(value):
    try:
        url = urlsplit(value)
        return (
            value.startswith("https://")
            and bool(url.hostname)
            and re.fullmatch(r"[a-z0-9.-]+(?::[0-9]+)?", url.netloc) is not None
            and re.fullmatch(r"(?:/[A-Za-z0-9._~-]+)*/?", url.path) is not None
            and not any(part in {".", ".."} for part in url.path.split("/"))
            and not url.query
            and not url.fragment
        )
    except ValueError:
        return False


def render(*, name, argo_namespace, workload_namespace, server, repository, revision, source_path):
    inventory = json.loads(INVENTORY.read_text(encoding="utf-8"))
    project = json.loads((ROOT / inventory["workloads_contract"]).read_text(encoding="utf-8"))
    boundary = json.loads((ROOT / inventory["bootstrap_boundary"]).read_text(encoding="utf-8"))
    guard = boundary["guard"]
    if (
        inventory["schema"] != "platform-bootstrap-inventory-v1"
        or inventory["workloads_project"] != project["project"]
        or inventory["owner"] != project["cluster_scoped_owner"]
        or inventory["owner"] != guard["cluster_scoped_bootstrap_owner"]
        or guard["workload_sync_scope"] != "namespace-only"
        or guard["registration_effect"] != "none"
        or inventory["registration_effect"] != "none"
        or inventory["automatic_sync"] is not False
        or project["auto_sync"] is not False
    ):
        raise ValueError("C3 inventory and repository guard disagree")
    if (
        not all(dns_label(value) for value in (name, argo_namespace, workload_namespace))
        or workload_namespace in {"default", argo_namespace}
        or workload_namespace.startswith("kube-")
    ):
        raise ValueError("An exact, dedicated workload namespace and valid resource names are required")
    if not all(https_location(value) for value in (repository, server)):
        raise ValueError("Use exact HTTPS repository and cluster URLs without user info or patterns")
    if not re.fullmatch(r"[0-9a-f]{40}", revision) or revision == "0" * 40:
        raise ValueError("An exact Git commit is required")
    parts = source_path.split("/")
    if not all(re.fullmatch(r"[A-Za-z0-9_.-]+", part) and part not in {".", ".."} for part in parts):
        raise ValueError("An exact relative source path is required")

    destination = {"server": server, "namespace": workload_namespace}
    project_name = inventory["workloads_project"]
    return {
        "apiVersion": "v1",
        "kind": "List",
        "items": [
            {
                "apiVersion": "argoproj.io/v1alpha1",
                "kind": "AppProject",
                "metadata": {"name": project_name, "namespace": argo_namespace},
                "spec": {
                    "sourceRepos": [repository],
                    "destinations": [destination],
                    "clusterResourceBlacklist": [{"group": "*", "kind": "*"}],
                    "namespaceResourceWhitelist": inventory["workload_resource_kinds"],
                },
            },
            {
                "apiVersion": "argoproj.io/v1alpha1",
                "kind": "Application",
                "metadata": {"name": name, "namespace": argo_namespace},
                "spec": {
                    "project": project_name,
                    "source": {"repoURL": repository, "targetRevision": revision, "path": source_path},
                    "destination": destination,
                },
            },
        ],
    }


def render_bootstrap(*, psa_version, **workload):
    """Keep the protected Bootstrap writer separate from the workload sync writer."""
    namespace_source = ROOT / "kubernetes/platform-bootstrap/namespaces/render_namespace.py"
    namespace = runpy.run_path(str(namespace_source))["render"](
        workload["workload_namespace"], psa_version
    )
    resources = render(**workload)["items"]
    return {
        "protected_bootstrap": {"apiVersion": "v1", "kind": "List", "items": [namespace, resources[0]]},
        "workload_sync": {"apiVersion": "v1", "kind": "List", "items": [resources[1]]},
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for option in ("name", "argo-namespace", "workload-namespace", "server", "repository", "revision", "source-path"):
        parser.add_argument("--" + option, required=True)
    parser.add_argument("--psa-version", help="emit separate Bootstrap and workload manifests")
    try:
        options = vars(parser.parse_args())
        psa_version = options.pop("psa_version")
        output = render(**options) if psa_version is None else render_bootstrap(psa_version=psa_version, **options)
        print(json.dumps(output, indent=2))
    except ValueError as error:
        parser.error(str(error))
