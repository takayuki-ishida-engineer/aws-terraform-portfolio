"""Render C3 workload manifests offline. The protected bootstrap owns registration.

Pass 10: this renderer is the single source of the Argo CD AppProject and Application
for the "workloads" project (the pass 9 hand-written templates under
kubernetes/gitops/argocd/ duplicated it with a different kind list and were removed).
Everything comes from the C3 contract files:

- kinds: kubernetes/platform-bootstrap/inventory.json workload_resource_kinds;
- destination namespaces: allowed_workload_namespaces in
  kubernetes/gitops/projects/m2a-workloads.json (one dedicated namespace per release
  unit, app -> data). An explicitly named --contract candidate file is labelled CANDIDATE
  and stops the shared-destination check; no wildcard or pattern is ever accepted;
- sync: auto_sync false -> no automated block, a deny window for automated syncs at all
  times (manual sync allowed), orphaned-resource warnings;
- scope: no cluster-scoped kind (empty clusterResourceWhitelist and a blacklist of all),
  Applications only in the Argo CD control namespace (sourceNamespaces), one exact
  HTTPS repository and one exact managed EKS cluster ARN (--server);
- admission: a ValidatingAdmissionPolicy and its Binding (protected bootstrap) deny any
  Application of the workloads project in the Argo CD control namespace whose
  destination is not that cluster ARN and one of the allowed workload namespaces;
- release lock: the Application source is the pre-rendered tree of the environment
  release lock (cicd/promotion/release_lock.py render), at an exact commit, and carries
  the lock's digest; an unreleased lock stops the render.
Nothing here registers, syncs or contacts a cluster.
"""

import sys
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


def load_contract(contract_path=None, *, _identity=False):
    """Return (inventory, project contract, boundary, candidate flag) after the guard checks."""
    inventory, inventory_sha = sc.read_json(INVENTORY)
    sc.check(inventory["workloads_contract"] == "kubernetes/gitops/projects/m2a-workloads.json"
             and inventory["bootstrap_boundary"] == "kubernetes/platform-bootstrap/policies/m2a-bootstrap-boundary.json",
             "C3_PATHS")
    committed = ROOT / inventory["workloads_contract"]
    path = committed if contract_path is None else Path(contract_path)
    project, contract_sha = sc.read_json(path)
    boundary, boundary_sha = sc.read_json(ROOT / inventory["bootstrap_boundary"])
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
    result = inventory, project, boundary, path != committed
    if _identity:
        return (*result, dict(inventory_sha256=inventory_sha, contract_sha256=contract_sha,
                              boundary_sha256=boundary_sha))
    return result


def allowed_namespaces(project, project_name):
    values = project.get("allowed_workload_namespaces")
    if values is None:
        raise ValueError("C3 contract BLOCKED: allowed_workload_namespaces is null (use --contract with a reviewed candidate)")
    if type(values) is not list or not values or not all(type(v) is str and v for v in values):
        raise ValueError("allowed_workload_namespaces must be a nonempty array of strings")
    namespaces = [v.replace("${project}", project_name) for v in values]
    if not namespaces or len(set(namespaces)) != len(namespaces) or not all(dns_label(n) and not n.startswith("kube-") and n != "default" for n in namespaces):
        raise ValueError("allowed_workload_namespaces must be exact namespace names")
    return namespaces


def release_lock(app, environment, project_name, namespace, *, _identity=False):
    """Return (lock path, lock sha256, digest) of a RELEASED environment lock."""
    apps = sc.applications()
    sc.check(app in apps and environment in ENVIRONMENTS, "LOCK_PATH")
    lock_path = apps[app]["release_dir"] + "/" + environment + ".json"
    lock, raw_sha = sc.read_json(ROOT / lock_path)
    if lock.get("status") != "RELEASED" or not lock.get("image") or lock.get("environment") != environment:
        raise ValueError("release lock " + lock_path + " is not RELEASED; record a release first (release-lock workflow)")
    if not re.fullmatch(r"sha256:[0-9a-f]{64}", lock["image"].get("digest", "")) or ("-" + environment + "-") not in lock["image"].get("ref", ""):
        raise ValueError("release lock image is not an environment digest reference")
    result = lock_path, raw_sha, lock["image"]["digest"]
    return (*result, lock) if _identity else result


def render(*, name, argo_namespace, workload_namespace, server, repository, revision, source_path,
           project_name=None, environment=None, app=None, contract=None,
           reference=None, expected_scope=None, artifactory_host=None, appdynamics_route=None, as_of_utc=None,
           observation=None, now=None, evidence_documents=None, database=False, settings=None, route_context=None, route_contract=None,
           apm_observation=None, apm_documents=None):
    projected = sc.project_selection(reference, expected_scope=expected_scope)
    sc.check(projected["gitops"] == "eks_argocd_capability" and project_name == expected_scope["project"]
             and environment == expected_scope["environment"], "ARGO_SCOPE_REQUIRED")
    inventory, project, _, candidate, c3 = load_contract(contract, _identity=True)
    if not all(dns_label(value) for value in (name, argo_namespace, workload_namespace)) or workload_namespace in {"default", argo_namespace} or workload_namespace.startswith("kube-"):
        raise ValueError("An exact, dedicated workload namespace and valid resource names are required")
    if not https_location(repository) or "?" in repository or "#" in repository or server != sc.eks_destination(expected_scope) or argo_namespace != sc.ARGO_CONTROL_NAMESPACE:
        raise ValueError("Exact repository, namespace and cluster ARN required")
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
    apps = sc.applications()
    if app not in apps or apps[app]["release_dir"] != RELEASE_DIR.format(app=app):
        raise ValueError("app is not a release unit of cicd/promotion/apps.json")
    if workload_namespace != project_name + "-" + apps[app]["namespace_suffix"]:
        raise ValueError("workload namespace does not belong to app " + app)
    project_ref = inventory["workloads_project"]
    sc.check(project_ref == "workloads", "ARGO_PROJECT_REQUIRED")
    # The shared project cannot depend on which release unit was rendered last.
    # C01-D (DUET-11B4-040/041): one shared AppProject with exactly the two dedicated
    # destinations, in the fixed order app -> data. Each Application keeps its own single
    # destination; cross-unit rejection needs admission and separate sync rights, which
    # the AppProject alone does not enforce.
    units = ("sample-api", "data-workloads")
    project_namespaces = [project_name + "-" + apps[unit]["namespace_suffix"] for unit in units]
    sc.check(not candidate and set(apps) == set(units)
             and len(set(project_namespaces)) == len(units)
             and namespaces == project_namespaces
             and argo_namespace not in project_namespaces
             and workload_namespace == project_name + "-" + apps[app]["namespace_suffix"],
             "SHARED_WORKLOAD_DESTINATION_CONTRACT_REQUIRED")
    rendered_root = RELEASE_DIR.format(app=app) + "/rendered/" + environment + "/"
    if source_path != rendered_root.rstrip("/") + ("/overlays/" + environment if app == "sample-api" else ""):
        raise ValueError("source path must be the release lock's pre-rendered tree " + rendered_root)
    lock_path, lock_sha256, digest, lock = release_lock(app, environment, project_name, workload_namespace,
                                                       _identity=True)
    sc.check(lock["schema"] == apps[app]["schema"]
             and lock["purpose"] == apps[app]["image_purpose"] and lock["registry"] == projected["registry"]
             and lock["image"]["ref"].endswith("@" + digest), "LOCK_MISMATCH")
    sc.assert_application_reference(lock["image"]["ref"], reference=reference, expected_scope=expected_scope,
                                    purpose=apps[app]["image_purpose"], artifactory_host=artifactory_host)
    release = runpy.run_path(str(sc.safe_path(ROOT / "cicd/promotion/release_lock.py")))
    release["scoped_lock"](lock, app, reference, expected_scope, artifactory_host)
    rendered, _ = release["_inventories"](app, reference, expected_scope, database)
    sc.check(rendered is not None, "RENDERED_RELEASE_REQUIRED")
    purpose = apps[app]["image_purpose"]
    inputs = dict(**sc.common_inputs(reference, expected_scope, purpose, artifactory_host), **c3,
                  image_ref=lock["image"]["ref"], lock_raw_sha256=lock_sha256,
                  lock_object_sha256=sc.digest(lock), revision=revision, source_path=source_path,
                  repository_url=repository, cluster_url=server, workload_namespace=workload_namespace,
                  argo_namespace=argo_namespace, application_name=name, rendered_inventory_sha256=rendered)
    sc.require_trusted_selection(reference, expected_scope=expected_scope, operation="argo-render",
                                 app=app, purpose=purpose, operation_inputs=inputs, observation=observation, now=now, evidence_documents=evidence_documents)
    sc.check(projected["trivy"], "SECURITY_SCAN_REQUIRED")
    if app == "sample-api":
        require_apm_materialization = release["require_apm_materialization"]
        require_apm_materialization(
            reference["selection"], project=project_name, environment=environment, gitops="eks_argocd_capability",
            appdynamics_route=appdynamics_route, as_of_utc=as_of_utc, reference=reference,
            expected_scope=expected_scope, lock=lock, settings=settings, database=database,
            route_context=route_context, route_contract=route_contract, artifactory_host=artifactory_host,
            observation=apm_observation, now=now, evidence_documents=apm_documents,
        )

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
            "destinations": [{"server": server, "namespace": n} for n in project_namespaces],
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
    policy, binding = destination_admission(project_name, project_ref, argo_namespace, server, project_namespaces, labels)
    return {"apiVersion": "v1", "kind": "List", "items": [app_project, policy, binding, application]}


def destination_admission(project_name, project_ref, argo_namespace, server, namespaces, labels):
    """Deny foreign destinations at admission (DUET-11B-242).

    The AppProject lists both unit destinations; this policy rejects any workloads-project
    Application in the Argo CD control namespace whose destination is not the exact cluster
    ARN and one of the allowed workload namespaces, or that names a destination by name.
    """
    name = project_name + "-argo-workload-destinations"
    allowed = "[" + ", ".join(json.dumps(n) for n in namespaces) + "]"
    destination = "object.spec.destination"
    policy = {
        "apiVersion": "admissionregistration.k8s.io/v1",
        "kind": "ValidatingAdmissionPolicy",
        "metadata": {"name": name, "labels": labels},
        "spec": {
            "failurePolicy": "Fail",
            "matchConstraints": {"resourceRules": [{
                "apiGroups": ["argoproj.io"], "apiVersions": ["*"],
                "operations": ["CREATE", "UPDATE"], "resources": ["applications"]}]},
            "matchConditions": [{
                "name": "workloads-project",
                "expression": "has(object.spec) && has(object.spec.project) && object.spec.project == "
                              + json.dumps(project_ref)}],
            "validations": [{
                "expression": "has(" + destination + ") && !has(" + destination + ".name)"
                              + " && has(" + destination + ".server) && " + destination + ".server == "
                              + json.dumps(server) + " && has(" + destination + ".namespace) && "
                              + destination + ".namespace in " + allowed,
                "message": "workloads Applications must target the managed cluster and an allowed workload namespace",
            }],
        },
    }
    # 11B 242 | Phase 04: confirm the EKS API server enforces this binding for argoproj.io Applications.
    binding = {
        "apiVersion": "admissionregistration.k8s.io/v1",
        "kind": "ValidatingAdmissionPolicyBinding",
        "metadata": {"name": name, "labels": labels},
        "spec": {
            "policyName": name,
            "validationActions": ["Deny"],
            "matchResources": {"namespaceSelector": {
                "matchLabels": {"kubernetes.io/metadata.name": argo_namespace}}},
        },
    }
    return policy, binding


def kinds_of(inventory):
    return [{"group": k["group"], "kind": k["kind"]} for k in inventory["workload_resource_kinds"]]


def render_bootstrap(*, psa_version, observation=None, now=None, evidence_documents=None, **workload):
    """Keep the protected Bootstrap writer separate from the workload sync writer."""
    resources = render(observation=observation, now=now, evidence_documents=evidence_documents, **workload)["items"]
    protected = [item for item in resources if item["kind"] != "Application"]
    workload_items = [item for item in resources if item["kind"] == "Application"]
    sc.check(len(workload_items) == 1 and len(protected) == len(resources) - 1, "BOOTSTRAP_SPLIT")
    namespace_source = ROOT / "kubernetes/platform-bootstrap/namespaces/render_namespace.py"
    namespace = runpy.run_path(str(namespace_source))["render"](
        workload["workload_namespace"], psa_version
    )
    return {
        "protected_bootstrap": {"apiVersion": "v1", "kind": "List", "items": [namespace, *protected]},
        "workload_sync": {"apiVersion": "v1", "kind": "List", "items": workload_items},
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
    except (ValueError, OSError, KeyError, TypeError, AttributeError) as error:
        parser.error(str(error))
