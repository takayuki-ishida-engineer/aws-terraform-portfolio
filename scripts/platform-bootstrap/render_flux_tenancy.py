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

Expected ownership (DUET-11B-223): the protected-bootstrap set of (gvk, namespace, name,
owner) is built deterministically from the security templates (the ClusterImagePolicy
variant of the selected registry), the Flux manifests listed in chart.candidate.json, the
workload Namespaces of the C3 contract and the tenancy objects rendered here, all owned by
the inventory owner. Its sha256 is a flux-tenancy input, and the bootstrap security
observation must report exactly that set.
"""

import sys
import json
import re
from pathlib import Path
import runpy

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "cicd/promotion"))
import selection_contract as sc
PARAMETERS = ROOT / "kubernetes/gitops/flux/tenancy.parameters.json"
FLUX_NAMESPACE = "flux-system"
SECURITY_TEMPLATES = ROOT / "kubernetes/platform-bootstrap/security"
FLUX_DIR = ROOT / "kubernetes/gitops/flux"
IMAGE_POLICY = {"ecr": "clusterimagepolicy.template.yaml", "artifactory": "clusterimagepolicy-artifactory.template.yaml"}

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


def template_objects(path, values):
    """Return [gvk, namespace, name] of each object of a committed template, variables substituted."""
    text = sc.read_bytes(path).decode("utf-8")
    objects = []
    for document in re.split(r"^---[ \t]*$", text, flags=re.M):
        api = re.findall(r"^apiVersion:[ \t]*(\S+)[ \t]*$", document, flags=re.M)
        kind = re.findall(r"^kind:[ \t]*(\S+)[ \t]*$", document, flags=re.M)
        if not api and not kind:
            continue
        metadata = re.search(r"^metadata:[ \t]*\n((?:[ \t]+.*\n?|[ \t]*\n)+)", document, flags=re.M)
        sc.check(len(api) == 1 and len(kind) == 1 and metadata is not None, "TEMPLATE_OBJECT")
        fields = {}
        for key in ("name", "namespace"):
            found = re.findall(r"^  " + key + r":[ \t]*(\S+)[ \t]*$", metadata.group(1), flags=re.M)
            sc.check(len(found) <= 1, "TEMPLATE_OBJECT")
            value = found[0].strip('"') if found else None
            for variable, replacement in values.items():
                value = None if value is None else value.replace("${" + variable + "}", replacement)
            sc.check(value is None or (sc._trimmed(value) and "$" not in value), "TEMPLATE_VARIABLE")
            fields[key] = value
        gvk = api[0] + "/" + kind[0]
        scope_kind = sc.FLUX_BOOTSTRAP_GVK.get(gvk)
        sc.check(scope_kind in ("cluster", "namespaced") and fields["name"] is not None
                 and (fields["namespace"] is None) == (scope_kind == "cluster"), "TEMPLATE_GVK")
        objects.append([gvk, fields["namespace"], fields["name"]])
    return objects


def expected_ownership(*, project_name, registry, policy_controller_namespace, namespaces, items, owner):
    """Build the expected protected-bootstrap ownership rows (DUET-11B-223)."""
    sc.check(registry in IMAGE_POLICY, "REGISTRY_SELECTION")
    values = {"project": project_name, "policy_controller_namespace": policy_controller_namespace}
    security = sorted(p.name for p in SECURITY_TEMPLATES.glob("*.template.yaml"))
    security = [n for n in security if n not in IMAGE_POLICY.values() or n == IMAGE_POLICY[registry]]
    chart, _ = sc.read_json(FLUX_DIR / "chart.candidate.json")
    manifests = chart["manifests"]
    sc.check(type(manifests) is list and len(set(manifests)) == len(manifests)
             and all(type(m) is str and re.fullmatch(r"[a-z0-9-]+\.template\.yaml", m) for m in manifests),
             "FLUX_MANIFESTS")
    objects = [o for n in security for o in template_objects(SECURITY_TEMPLATES / n, values)]
    objects += [o for m in manifests for o in template_objects(FLUX_DIR / m, values)]
    objects += [["v1/Namespace", None, n] for n in namespaces]
    objects += [[i["apiVersion"] + "/" + i["kind"], i["metadata"]["namespace"], i["metadata"]["name"]] for i in items]
    # 11B 223 | Phase 04: confirm the observer reports this owner value for every protected-bootstrap object.
    return [[gvk, namespace, name, owner] for gvk, namespace, name in objects]


def render(*, project_name, policy_controller_namespace, contract=None, parameters=None, reference=None,
           expected_scope=None, observation=None, now=None, evidence_documents=None):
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
    # The registry-pull Secrets also go to the policy-controller namespace, an environment input
    # (registry-pull-credentials.template.yaml); the same limits as its security binding apply.
    if (not workloads["dns_label"](policy_controller_namespace or "") or policy_controller_namespace.startswith("kube-")
            or policy_controller_namespace in {"default", "vault-system", "registry-auth", project_name + "-registry-auth",
                                               FLUX_NAMESPACE, *namespaces}):
        raise ValueError("policy_controller_namespace must be a dedicated DNS label")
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
    ownership = expected_ownership(project_name=project_name, registry=projection["registry"],
                                   policy_controller_namespace=policy_controller_namespace,
                                   namespaces=namespaces, items=items, owner=inventory["owner"])
    inputs = dict(**c3, project=project_name, gitops=projection["gitops"], parameters_sha256=parameters_sha,
                  expected_ownership_sha256=sc.ownership_sha256(ownership))
    sc.require_trusted_selection(reference, expected_scope=expected_scope, operation="flux-tenancy",
                                 app=None, purpose=None, operation_inputs=inputs, observation=observation, now=now,
                                 evidence_documents=evidence_documents)
    return {"protected_bootstrap": {"apiVersion": "v1", "kind": "List", "items": items}}


if __name__ == "__main__":
    parser = sc.Parser(allow_abbrev=False, description=__doc__.splitlines()[0])
    parser.add_argument("--project-name", required=True)
    parser.add_argument("--policy-controller-namespace", required=True)
    sc.add_inputs(parser, "expected")
    parser.add_argument("--contract", help="reviewed candidate contract file (while the committed one is BLOCKED)")
    parser.add_argument("--parameters", help="tenancy parameters (default kubernetes/gitops/flux/tenancy.parameters.json)")
    try:
        args = parser.parse_args()
        reference, scope = sc.inputs(args, "expected")
        print(json.dumps(render(reference=reference, expected_scope=scope, project_name=args.project_name, policy_controller_namespace=args.policy_controller_namespace, contract=args.contract, parameters=args.parameters), indent=2))
    except (ValueError, OSError, KeyError, TypeError, AttributeError) as error:
        parser.error(str(error))
