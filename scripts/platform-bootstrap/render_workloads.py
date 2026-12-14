"""Render C3 workload manifests offline. The protected bootstrap owns registration.

Pass 10: this renderer is the single source of the Argo CD AppProject and Application
for the "workloads" project (the pass 9 hand-written templates under
kubernetes/gitops/argocd/ duplicated it with a different kind list and were removed).
Everything comes from the C3 contract files:

- kinds: kubernetes/platform-bootstrap/inventory.json workload_resource_kinds;
- destination namespaces: allowed_workload_namespaces in
  kubernetes/gitops/projects/m2a-workloads.json. While that value is null (contract
  BLOCKED) only an explicitly named --contract candidate file can supply it, and the
  output says CANDIDATE; no wildcard or pattern is ever accepted;
- sync: auto_sync false -> no automated block, a deny window for automated syncs at all
  times (manual sync allowed), orphaned-resource warnings;
- scope: no cluster-scoped kind (empty clusterResourceWhitelist and a blacklist of all),
  Applications only in the Argo CD control namespace (sourceNamespaces), one exact
  repository and one exact cluster URL;
- release lock: the Application source is the pre-rendered tree of the environment
  release lock (cicd/promotion/release_lock.py render), at an exact commit, and carries
  the lock's digest; an unreleased lock stops the render.
Nothing here registers, syncs or contacts a cluster.
"""

import sys
import hashlib
import json
from pathlib import Path
import re
import runpy
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "cicd/promotion"))
import selection_contract as sc
INVENTORY = ROOT / "kubernetes/platform-bootstrap/inventory.json"
ENVIRONMENTS = ("dev", "stg", "prod")
RELEASE_DIR = "kubernetes/apps/{app}/releases"


def dns_label(value):
    return isinstance(value, str) and re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", value) is not None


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


def load_contract(contract_path=None):
    """Return (inventory, project contract, boundary, candidate flag) after the guard checks."""
    inventory = json.loads(INVENTORY.read_text(encoding="utf-8"))
    committed = ROOT / inventory["workloads_contract"]
    path = committed if contract_path is None else Path(contract_path)
    project = json.loads(path.read_text(encoding="utf-8"))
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
    kinds = inventory["workload_resource_kinds"]
    if (
        not isinstance(kinds, list)
        or not kinds
        or any(set(k) != {"group", "kind"} or "*" in k["group"] + k["kind"] or not re.fullmatch(r"[A-Z][A-Za-z]+", k["kind"]) for k in kinds)
        or len({(k["group"], k["kind"]) for k in kinds}) != len(kinds)
        or any(k["kind"] in {"Namespace", "Role", "RoleBinding", "ClusterRole", "ClusterRoleBinding", "Secret", "PeerAuthentication", "ResourceQuota", "LimitRange"} for k in kinds)
    ):
        raise ValueError("workload kinds must be exact, unique, namespace-scoped and outside the bootstrap-owned set")
    return inventory, project, boundary, path != committed


def allowed_namespaces(project, project_name):
    values = project.get("allowed_workload_namespaces")
    if values is None:
        raise ValueError("C3 contract BLOCKED: allowed_workload_namespaces is null (use --contract with a reviewed candidate)")
    namespaces = [v.replace("${project}", project_name) for v in values]
    if not namespaces or len(set(namespaces)) != len(namespaces) or not all(dns_label(n) and not n.startswith("kube-") and n != "default" for n in namespaces):
        raise ValueError("allowed_workload_namespaces must be exact namespace names")
    return namespaces


def release_lock(app, environment, project_name, namespace):
    """Return (lock path, lock sha256, digest) of a RELEASED environment lock."""
    lock_path = RELEASE_DIR.format(app=app) + "/" + environment + ".json"
    raw = (ROOT / lock_path).read_bytes()
    lock = json.loads(raw)
    if lock.get("status") != "RELEASED" or not lock.get("image") or lock.get("environment") != environment:
        raise ValueError("release lock " + lock_path + " is not RELEASED; record a release first (release-lock workflow)")
    if not re.fullmatch(r"sha256:[0-9a-f]{64}", lock["image"].get("digest", "")) or ("-" + environment + "-") not in lock["image"].get("ref", ""):
        raise ValueError("release lock image is not an environment digest reference")
    return lock_path, hashlib.sha256(raw).hexdigest(), lock["image"]["digest"]


def render(*, name, argo_namespace, workload_namespace, server, repository, revision, source_path,
           project_name=None, environment=None, app=None, contract=None,
           reference=None, expected_scope=None, artifactory_host=None, appdynamics_route=None, as_of_utc=None):
    projected = sc.project_selection(reference, expected_scope=expected_scope)
    sc.check(projected["gitops"] == "eks_argocd_capability" and project_name == expected_scope["project"]
             and environment == expected_scope["environment"], "ARGO_SCOPE_REQUIRED")
    inventory, project, _, candidate = load_contract(contract)
    if not all(dns_label(value) for value in (name, argo_namespace, workload_namespace)) or workload_namespace in {"default", argo_namespace} or workload_namespace.startswith("kube-"):
        raise ValueError("An exact, dedicated workload namespace and valid resource names are required")
    if not all(https_location(value) for value in (repository, server)):
        raise ValueError("Use exact HTTPS repository and cluster URLs without user info or patterns")
    if not re.fullmatch(r"[0-9a-f]{40}", revision) or revision == "0" * 40:
        raise ValueError("An exact Git commit is required")
    parts = source_path.split("/")
    if not all(re.fullmatch(r"[A-Za-z0-9_.-]+", part) and part not in {".", ".."} for part in parts):
        raise ValueError("An exact relative source path is required")
    if not dns_label(project_name or "") or environment not in ENVIRONMENTS or not dns_label(app or ""):
        raise ValueError("project_name, environment (dev|stg|prod) and app are required")
    namespaces = allowed_namespaces(project, project_name)
    if workload_namespace not in namespaces:
        raise ValueError("workload namespace is not in allowed_workload_namespaces")
    # Pass 11: only release units of cicd/promotion/apps.json, each in its own namespace
    # (sample-api -> <project>-app, data-workloads -> <project>-data).
    apps = json.loads((ROOT / "cicd/promotion/apps.json").read_text(encoding="utf-8"))["apps"]
    if app not in apps or apps[app]["release_dir"] != RELEASE_DIR.format(app=app):
        raise ValueError("app is not a release unit of cicd/promotion/apps.json")
    if workload_namespace != project_name + "-" + apps[app]["namespace_suffix"]:
        raise ValueError("workload namespace does not belong to app " + app)
    rendered_root = RELEASE_DIR.format(app=app) + "/rendered/" + environment + "/"
    if source_path != rendered_root.rstrip("/") + ("/overlays/" + environment if app == "sample-api" else ""):
        raise ValueError("source path must be the release lock's pre-rendered tree " + rendered_root)
    lock_path, lock_sha256, digest = release_lock(app, environment, project_name, workload_namespace)

    raw = (ROOT / lock_path).read_bytes()
    lock = json.loads(raw)
    sc.check(hashlib.sha256(raw).hexdigest() == lock_sha256 and lock["schema"] == apps[app]["schema"]
             and lock["purpose"] == apps[app]["image_purpose"] and lock["registry"] == projected["registry"]
             and lock["image"]["ref"].endswith("@" + digest), "LOCK_MISMATCH")
    sc.assert_application_reference(lock["image"]["ref"], reference=reference, expected_scope=expected_scope,
                                    purpose=apps[app]["image_purpose"], artifactory_host=artifactory_host)
    sc.require_trusted_selection(reference, expected_scope=expected_scope)
    sc.check(projected["trivy"], "SECURITY_SCAN_REQUIRED")
    if app == "sample-api":
        require_apm_materialization = runpy.run_path(
            str(ROOT / "cicd/promotion/release_lock.py")
        )["require_apm_materialization"]
        require_apm_materialization(
            reference["selection"], project=project_name, environment=environment, gitops="eks_argocd_capability",
            appdynamics_route=appdynamics_route, as_of_utc=as_of_utc,
        )

    project_ref = inventory["workloads_project"]
    status = "CANDIDATE" if candidate else project.get("status", "BLOCKED")
    labels = {"app.kubernetes.io/part-of": project_name, "platform.c3/contract-status": status.lower()}
    app_project = {
        "apiVersion": "argoproj.io/v1alpha1",
        "kind": "AppProject",
        "metadata": {"name": project_ref, "namespace": argo_namespace, "labels": labels,
                     "finalizers": ["resources-finalizer.argocd.argoproj.io"]},
        "spec": {
            "description": "Namespace-only workloads of " + project_name + "-" + environment + "; cluster scope is bootstrap-owned.",
            "sourceRepos": [repository],
            "sourceNamespaces": [argo_namespace],
            "destinations": [{"server": server, "namespace": n} for n in namespaces],
            "clusterResourceWhitelist": [],
            "clusterResourceBlacklist": [{"group": "*", "kind": "*"}],
            "namespaceResourceWhitelist": kinds_of(inventory),
            "orphanedResources": {"warn": True},
            "syncWindows": [{"kind": "deny", "schedule": "* * * * *", "duration": "24h",
                             "applications": ["*"], "manualSync": True}],
            "roles": [{"name": "read-only", "description": "Read-only view of workloads applications.",
                       "policies": ["p, proj:" + project_ref + ":read-only, applications, get, " + project_ref + "/*, allow"]}],
        },
    }
    application = {
        "apiVersion": "argoproj.io/v1alpha1",
        "kind": "Application",
        "metadata": {
            "name": name,
            "namespace": argo_namespace,
            "labels": labels,
            "annotations": {
                "release-lock/path": lock_path,
                "release-lock/sha256": lock_sha256,
                "release-lock/digest": digest,
                "notifications.argoproj.io/subscribe.on-sync-failed.alertmanager": "",
                "notifications.argoproj.io/subscribe.on-health-degraded.alertmanager": "",
            },
            "finalizers": ["resources-finalizer.argocd.argoproj.io"],
        },
        "spec": {
            "project": project_ref,
            "source": {"repoURL": repository, "targetRevision": revision, "path": source_path},
            "destination": {"server": server, "namespace": workload_namespace},
            # No "automated" block: manual sync of a reviewed commit only (auto_sync false).
            "syncPolicy": {
                "syncOptions": ["CreateNamespace=false", "ServerSideApply=true", "PruneLast=true", "FailOnSharedResource=true"],
                "retry": {"limit": 3, "backoff": {"duration": "10s", "factor": 2, "maxDuration": "2m"}},
            },
        },
    }
    return {"apiVersion": "v1", "kind": "List", "items": [app_project, application]}


def kinds_of(inventory):
    return [{"group": k["group"], "kind": k["kind"]} for k in inventory["workload_resource_kinds"]]


def render_bootstrap(*, psa_version, **workload):
    """Keep the protected Bootstrap writer separate from the workload sync writer."""
    resources = render(**workload)["items"]
    namespace_source = ROOT / "kubernetes/platform-bootstrap/namespaces/render_namespace.py"
    namespace = runpy.run_path(str(namespace_source))["render"](
        workload["workload_namespace"], psa_version
    )
    return {
        "protected_bootstrap": {"apiVersion": "v1", "kind": "List", "items": [namespace, resources[0]]},
        "workload_sync": {"apiVersion": "v1", "kind": "List", "items": [resources[1]]},
    }


if __name__ == "__main__":
    parser = sc.Parser(allow_abbrev=False, description=__doc__.splitlines()[0])
    for option in ("name", "argo-namespace", "workload-namespace", "server", "repository", "revision", "source-path",
                   "project-name", "environment", "app"):
        parser.add_argument("--" + option, required=True)
    sc.add_inputs(parser, "expected")
    parser.add_argument("--contract", help="reviewed candidate contract file (while the committed one is BLOCKED)")
    parser.add_argument("--psa-version", help="emit separate Bootstrap and workload manifests")
    parser.add_argument("--artifactory-host")
    try:
        args = parser.parse_args()
        reference, scope = sc.inputs(args, "expected")
        options = {k: v for k, v in vars(args).items() if not k.startswith("expected_")}
        options.update(reference=reference, expected_scope=scope)
        psa_version = options.pop("psa_version")
        output = render(**options) if psa_version is None else render_bootstrap(psa_version=psa_version, **options)
        print(json.dumps(output, indent=2))
    except (ValueError, OSError) as error:
        parser.error(str(error))
