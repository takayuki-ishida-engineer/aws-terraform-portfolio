"""Render the Flux tenancy restriction (C3 equivalent for gitops_engine = flux_cd), offline.

Pass 11. Argo CD confines the workloads through the AppProject that render_workloads.py
renders from the C3 contract. With Flux the same boundary comes from impersonation:
kustomize-controller runs with --default-service-account and --no-cross-namespace-refs
(kubernetes/gitops/flux/values.template.yaml), so a Kustomization without
spec.serviceAccountName has no permissions, and every workload Kustomization names a
reconciler ServiceAccount whose rights are exactly:

- the C3 workload kinds (kubernetes/platform-bootstrap/inventory.json
  workload_resource_kinds), namespaced, in exactly one allowed workload namespace
  (allowed_workload_namespaces of the C3 contract, or an explicit --contract candidate
  while the committed contract is BLOCKED);
- no cluster-scoped kind, no Role/RoleBinding/Secret/Namespace/quota objects
  (bootstrap-owned set of render_workloads.load_contract);
- a ResourceQuota and LimitRange per namespace (kubernetes/gitops/flux/tenancy.parameters.json).

The release Kustomizations (<project>-app-release, <project>-data-release) apply only
the generated substitutions ConfigMaps in flux-system; their reconciler may manage
ConfigMaps in flux-system and nothing else.

The output has the same split as render_workloads.render_bootstrap:
"protected_bootstrap" (ServiceAccounts, Roles, RoleBindings, quotas; applied by the
platform owner, never by a tenant reconciler) and no workload items. Nothing is applied
or contacted here.
"""

import sys
import json
from pathlib import Path
import runpy

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "cicd/promotion"))
import selection_contract as sc
PARAMETERS = ROOT / "kubernetes/gitops/flux/tenancy.parameters.json"
FLUX_NAMESPACE = "flux-system"

workloads = runpy.run_path(str(Path(__file__).with_name("render_workloads.py")))


def plural(kind):
    lower = kind.lower()
    if lower.endswith("s"):
        return lower + "es"
    if lower.endswith("y"):
        return lower[:-1] + "ies"
    return lower + "s"


def rules_for(kinds, verbs):
    groups = {}
    for item in kinds:
        groups.setdefault(item["group"], []).append(plural(item["kind"]))
    return [{"apiGroups": [group], "resources": sorted(resources), "verbs": list(verbs)}
            for group, resources in sorted(groups.items())]


def render(*, project_name, contract=None, parameters=None, reference=None, expected_scope=None,
           observation=None, now=None, evidence_documents=None):
    projection = sc.project_selection(reference, expected_scope=expected_scope)
    sc.check(project_name == expected_scope["project"] and projection["gitops"] == "flux_cd",
             "FLUX_SCOPE_REQUIRED")
    sc.check(projection["kustomize"], "KUSTOMIZE_REQUIRED")
    if not workloads["dns_label"](project_name or ""):
        raise ValueError("project_name must be a DNS label")
    inventory, project, _, candidate, c3 = workloads["load_contract"](contract, _identity=True)
    namespaces = workloads["allowed_namespaces"](project, project_name)
    params, parameters_sha = sc.read_json(parameters or PARAMETERS)
    configured = {k.replace("${project}", project_name): v for k, v in params["namespaces"].items()}
    if sorted(configured) != sorted(namespaces):
        raise ValueError("tenancy parameters must cover exactly the allowed workload namespaces")
    verbs = params["verbs"]
    if set(verbs) - {"get", "list", "watch", "create", "update", "patch", "delete"}:
        raise ValueError("only object verbs are allowed (no escalate, bind, impersonate or *)")
    inputs = dict(**c3, project=project_name, gitops=projection["gitops"], parameters_sha256=parameters_sha)
    sc.require_trusted_selection(reference, expected_scope=expected_scope, operation="flux-tenancy",
                                 app=None, purpose=None, operation_inputs=inputs, observation=observation, now=now,
                                 evidence_documents=evidence_documents)
    status = "CANDIDATE" if candidate else project.get("status", "BLOCKED")
    labels = {"app.kubernetes.io/part-of": project_name, "platform.c3/contract-status": status.lower(),
              "platform.c3/gitops-engine": "flux"}
    rules = rules_for(inventory["workload_resource_kinds"], verbs)
    items = []
    for namespace in namespaces:
        entry = configured[namespace]
        reconciler = entry["reconciler"].replace("${project}", project_name)
        if not workloads["dns_label"](reconciler):
            raise ValueError("reconciler name must be a DNS label")
        items += [
            {"apiVersion": "v1", "kind": "ServiceAccount",
             "metadata": {"name": reconciler, "namespace": FLUX_NAMESPACE, "labels": labels},
             "automountServiceAccountToken": False},
            {"apiVersion": "rbac.authorization.k8s.io/v1", "kind": "Role",
             "metadata": {"name": "flux-reconciler", "namespace": namespace, "labels": labels},
             "rules": rules},
            {"apiVersion": "rbac.authorization.k8s.io/v1", "kind": "RoleBinding",
             "metadata": {"name": "flux-reconciler", "namespace": namespace, "labels": labels},
             "roleRef": {"apiGroup": "rbac.authorization.k8s.io", "kind": "Role", "name": "flux-reconciler"},
             "subjects": [{"kind": "ServiceAccount", "name": reconciler, "namespace": FLUX_NAMESPACE}]},
            {"apiVersion": "v1", "kind": "ResourceQuota",
             "metadata": {"name": "workload-quota", "namespace": namespace, "labels": labels},
             "spec": {"hard": dict(entry["resource_quota"])}},
            {"apiVersion": "v1", "kind": "LimitRange",
             "metadata": {"name": "workload-defaults", "namespace": namespace, "labels": labels},
             "spec": {"limits": [{"type": "Container",
                                  "default": dict(params["limit_range"]["default"]),
                                  "defaultRequest": dict(params["limit_range"]["defaultRequest"]),
                                  "max": dict(params["limit_range"]["max"])}]}},
        ]
    release = params["release_reconciler"].replace("${project}", project_name)
    items += [
        {"apiVersion": "v1", "kind": "ServiceAccount",
         "metadata": {"name": release, "namespace": FLUX_NAMESPACE, "labels": labels},
         "automountServiceAccountToken": False},
        {"apiVersion": "rbac.authorization.k8s.io/v1", "kind": "Role",
         "metadata": {"name": "flux-release-substitutions", "namespace": FLUX_NAMESPACE, "labels": labels},
         "rules": [{"apiGroups": [""], "resources": ["configmaps"], "verbs": list(verbs)}]},
        {"apiVersion": "rbac.authorization.k8s.io/v1", "kind": "RoleBinding",
         "metadata": {"name": "flux-release-substitutions", "namespace": FLUX_NAMESPACE, "labels": labels},
         "roleRef": {"apiGroup": "rbac.authorization.k8s.io", "kind": "Role", "name": "flux-release-substitutions"},
         "subjects": [{"kind": "ServiceAccount", "name": release, "namespace": FLUX_NAMESPACE}]},
    ]
    return {"protected_bootstrap": {"apiVersion": "v1", "kind": "List", "items": items}}


if __name__ == "__main__":
    parser = sc.Parser(allow_abbrev=False, description=__doc__.splitlines()[0])
    parser.add_argument("--project-name", required=True)
    sc.add_inputs(parser, "expected")
    parser.add_argument("--contract", help="reviewed candidate contract file (while the committed one is BLOCKED)")
    parser.add_argument("--parameters", help="tenancy parameters (default kubernetes/gitops/flux/tenancy.parameters.json)")
    try:
        args = parser.parse_args()
        reference, scope = sc.inputs(args, "expected")
        print(json.dumps(render(reference=reference, expected_scope=scope, project_name=args.project_name, contract=args.contract, parameters=args.parameters), indent=2))
    except (ValueError, OSError, KeyError, TypeError, AttributeError) as error:
        parser.error(str(error))
