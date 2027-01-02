"""Render the admission policies, roles and isolation objects of the protected bootstrap on stdout. Offline.

Everything comes from infra/catalog/cluster-access.json. The policies close what role based access alone leaves open:

  protected-namespaces    only the bootstrap creates or deletes a namespace or changes its security labels. The managed
                          Argo CD could otherwise do it, because EKS grants its role namespace rights in the whole cluster
  protected-definitions   only the bootstrap and the EKS add-on manager change custom resource definitions; Argo CD only its own
  argocd-applications     Applications use the project workloads, ApplicationSets are refused, AppProjects belong to the bootstrap
  workload-subresources   no exec, attach, port forward or debug container in a workload namespace, except the break-glass group
  system-agents           privileged namespaces run only their named agent, started by its named writer
  responder-scope         a responder may change two Pod labels and the schedulable flag of a node, nothing else

An agent without a known DaemonSet (field daemonset null) gets no policy, and its namespace cannot be created: closed until
the readback.

usage: render_admission.py --project <token> --account <12 digits> --bootstrap-role <name> --argocd-role <name> --registry <ECR host>
       --environment dev|stg|prod
"""
import argparse
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[3]
CATALOG = ROOT / "infra/catalog/cluster-access.json"
BREAK_GLASS, RESPONDERS = "portfolio:break-glass", "portfolio:incident-responders"
ADDON_MANAGER, DAEMON_SETS = "eks:addon-manager", "system:serviceaccount:kube-system:daemon-set-controller"
SECURITY_LABEL = "(k.startsWith('pod-security.kubernetes.io/') || k == 'policy.sigstore.dev/include' || k == 'kubernetes.io/metadata.name')"
FORBIDDEN_VERBS = {"*", "bind", "escalate", "impersonate", "deletecollection"}
WRITES = {"create", "delete", "patch", "update"}
NODE_FIELDS = ("configSource", "externalID", "podCIDR", "podCIDRs", "providerID", "taints")  # a node specification without the flag unschedulable


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def catalog(project):
    need(re.fullmatch(r"[a-z]([a-z0-9-]{0,8}[a-z0-9])?", project), "project")
    data = json.loads(CATALOG.read_text(encoding="utf-8").replace("${project}", project))
    check(data)
    return data


def check(data):
    """The table itself stays narrow, whoever edits it."""
    for name, row in data["groups"].items():
        need(re.fullmatch(r"portfolio:[a-z-]+", name), "group:" + name)
        need(row["namespaces"] is None or set(row["namespaces"]) <= set(data["workload_namespaces"]), "namespace:" + name)
        for rule in row["rules"]:
            need(not FORBIDDEN_VERBS & set(rule["verbs"]) and "*" not in rule["resources"] + rule["apiGroups"], "wildcard:" + name)
            need(not {"secrets", "pods/exec", "pods/attach", "nodes/proxy", "serviceaccounts/token"} & set(rule["resources"]), "sensitive_resource:" + name)
            if row["namespaces"] is None:
                need(not WRITES & set(rule["verbs"]) or (name == RESPONDERS and set(rule["resources"]) == {"nodes", "pods"} and WRITES & set(rule["verbs"]) == {"patch"}), "cluster_write:" + name)
    names = [(row["namespace"], lease) for row in data["leases"].values() for lease in row["names"]]
    need(len(set(names)) == len(names) and not {space for space, _ in names} & {"kube-system", "istio-system"}, "lease")


def policy(name, rules, validations, *, conditions=(), selector=None):
    pair = ({"apiVersion": "admissionregistration.k8s.io/v1", "kind": "ValidatingAdmissionPolicy", "metadata": {"name": name},
             "spec": {"failurePolicy": "Fail",
                      "matchConstraints": {"resourceRules": [{"apiGroups": [group], "apiVersions": ["*"], "operations": operations, "resources": resources} for group, operations, resources in rules]},
                      "matchConditions": [{"name": f"c{number}", "expression": text} for number, text in enumerate(conditions)],
                      "validations": [{"expression": expression, "message": message} for expression, message in validations]}},
            {"apiVersion": "admissionregistration.k8s.io/v1", "kind": "ValidatingAdmissionPolicyBinding", "metadata": {"name": name},
             "spec": {"policyName": name, "validationActions": ["Deny"], **({"matchResources": {"namespaceSelector": {"matchLabels": selector}}} if selector else {})}})
    return pair


def listed(values):
    return "[" + ", ".join("'" + value + "'" for value in values) + "]"


def equal(*paths):
    """These optional fields keep their presence and their value."""
    return " && ".join(f"has(object.{path}) == has(oldObject.{path}) && (!has(object.{path}) || object.{path} == oldObject.{path})" for path in paths)


def policies(data, account, bootstrap_role, argocd_role, images):
    bootstrap = f"request.userInfo.username.startsWith('arn:aws:sts::{account}:assumed-role/{bootstrap_role}/')"
    argocd = f"request.userInfo.username.startsWith('arn:aws:sts::{account}:assumed-role/{argocd_role}/')"
    outside = "!(" + bootstrap + ")"
    known = {name: row for name, row in data["system_agents"].items() if row["daemonset"]}
    managed = sorted(row["namespace"] for row in known.values() if row["writer"] == "eks-addon")
    same = "(!has(%s.metadata.labels) || %s.metadata.labels.all(k, !" + SECURITY_LABEL + " || (has(%s.metadata.labels) && k in %s.metadata.labels && %s.metadata.labels[k] == %s.metadata.labels[k])))"
    keep = same % (("object",) * 2 + ("oldObject",) * 3 + ("object",)) + " && " + same % (("oldObject",) * 2 + ("object",) * 3 + ("oldObject",))
    out = [
        policy("protected-namespaces", [("", ["CREATE", "UPDATE", "DELETE"], ["namespaces"])],
               [(f"request.operation == 'UPDATE' ? ({keep}) : (request.operation == 'CREATE' && ((request.userInfo.username == '{ADDON_MANAGER}' && request.name in {listed(managed)})"
                 f" || ({argocd} && request.name == 'argocd')))",
                 "Namespaces and their security labels belong to the protected bootstrap.")], conditions=[outside]),
        policy("protected-definitions", [("apiextensions.k8s.io", ["CREATE", "UPDATE", "DELETE"], ["customresourcedefinitions"])],
               [(f"request.userInfo.username == '{ADDON_MANAGER}' || ({argocd} && request.name in ['applications.argoproj.io', 'applicationsets.argoproj.io', 'appprojects.argoproj.io'])",
                 "Custom resource definitions belong to the protected bootstrap.")],
               conditions=[outside, "!('system:masters' in request.userInfo.groups)"]),
        policy("argocd-applications", [("argoproj.io", ["CREATE", "UPDATE"], ["applications", "applicationsets"]), ("argoproj.io", ["CREATE", "UPDATE", "DELETE"], ["appprojects"])],
               [(f"request.operation == 'DELETE' || ({argocd} && request.name == 'default' && object.kind == 'AppProject') || (object.kind == 'Application' && object.spec.project == 'workloads' && request.namespace == 'argocd' && has(object.spec.source) && !has(object.spec.sources)"
                 " && !has(object.spec.source.plugin))", "Only Applications of the project workloads with one source and without a plugin are accepted."),
                ("request.operation != 'DELETE'", "AppProjects belong to the protected bootstrap.")], conditions=[outside]),
        policy("workload-subresources", [("", ["CONNECT"], ["pods/attach", "pods/exec", "pods/portforward"]), ("", ["UPDATE"], ["pods/ephemeralcontainers"])],
               [(f"'{BREAK_GLASS}' in request.userInfo.groups", "No interactive access to workloads. Use the break-glass procedure.")],
               selector={"policy.sigstore.dev/include": "true"}),
        policy("responder-scope", [("", ["UPDATE"], ["nodes", "pods"])],
               [(equal("metadata.annotations", "metadata.finalizers", "metadata.ownerReferences")
                 + " && (object.kind == 'Pod' ? (object.spec == oldObject.spec && object.metadata.labels.all(k, k in ['app', 'response'] || (k in oldObject.metadata.labels && object.metadata.labels[k] == oldObject.metadata.labels[k]))"
                 " && oldObject.metadata.labels.all(k, k == 'app' || k in object.metadata.labels) && has(object.metadata.labels.response) && object.metadata.labels.response == 'quarantine')"
                 " : (object.metadata.labels == oldObject.metadata.labels && " + equal(*("spec." + field for field in NODE_FIELDS)) + "))", "A responder may set the quarantine labels of a Pod or cordon a node.")],
               conditions=[f"'{RESPONDERS}' in request.userInfo.groups"]),
    ]
    out += [agent(name, row, images, bootstrap) for name, row in sorted(known.items())]
    return out


def agent(name, row, images, bootstrap):
    """Privileged namespace of one agent: named writer, named DaemonSet, and for our own agent also image and host paths."""
    pod, template = "object.spec", "object.spec.template.spec"
    writer = f"request.userInfo.username == '{ADDON_MANAGER}'" if row["writer"] == "eks-addon" else bootstrap
    owned = "has(object.metadata.ownerReferences) && object.metadata.ownerReferences.exists(o, o.kind == 'DaemonSet'" + f" && o.name == '{row['daemonset']}')"

    def content(spec):
        if row["writer"] == "eks-addon":
            return f"{spec}.serviceAccountName == '{row['service_account']}'"
        image = f"c.image.startsWith('{images}{row['image']}@sha256:') && c.image.matches('@sha256:[0-9a-f]{{64}}$')"
        every = f"{spec}.containers.all(c, {image}) && (!has({spec}.initContainers) || {spec}.initContainers.all(c, {image}))"
        paths = f"(!has({spec}.volumes) || {spec}.volumes.all(v, !has(v.hostPath) || v.hostPath.path in {listed(sorted(row['host_paths_write'] + row['host_paths_read']))}))"
        mounts = (f"{spec}.containers.all(c, !has(c.volumeMounts) || c.volumeMounts.all(m, {spec}.volumes.exists(v, v.name == m.name && (!has(v.hostPath) || v.hostPath.path in {listed(row['host_paths_write'])}"
                  " || (has(m.readOnly) && m.readOnly)))))")
        return f"{spec}.serviceAccountName == '{row['service_account']}' && {every} && {paths} && {mounts}"
    return policy("system-agent-" + name, [("apps", ["CREATE", "UPDATE"], ["daemonsets", "deployments", "replicasets", "statefulsets"]), ("batch", ["CREATE", "UPDATE"], ["cronjobs", "jobs"]), ("", ["CREATE"], ["pods"])],
                  [(f"object.kind == 'DaemonSet' ? ({writer} && object.metadata.name == '{row['daemonset']}' && {content(template)}) : (object.kind == 'Pod' && request.userInfo.username == '{DAEMON_SETS}' && {owned} && {content(pod)})",
                    f"The namespace {row['namespace']} runs only its named agent.")], selector={"kubernetes.io/metadata.name": row["namespace"]})


def access(data):
    """Roles and bindings of the table, and the isolation policy per workload namespace."""
    out = []
    for group, row in sorted(data["groups"].items()):
        name, subject = group.replace(":", "-"), [{"kind": "Group", "name": group, "apiGroup": "rbac.authorization.k8s.io"}]
        for namespace in row["namespaces"] or [None]:
            prefix, place = ("Cluster", {}) if namespace is None else ("", {"namespace": namespace})
            out += [{"apiVersion": "rbac.authorization.k8s.io/v1", "kind": prefix + "Role", "metadata": {"name": name, **place}, "rules": row["rules"]},
                    {"apiVersion": "rbac.authorization.k8s.io/v1", "kind": prefix + "RoleBinding", "metadata": {"name": name, **place}, "subjects": subject,
                     "roleRef": {"apiGroup": "rbac.authorization.k8s.io", "kind": prefix + "Role", "name": name}}]
    for name, row in sorted(data["leases"].items()):
        place = {"name": name + "-leases", "namespace": row["namespace"]}
        out += [{"apiVersion": "rbac.authorization.k8s.io/v1", "kind": "Role", "metadata": place, "rules": [
                    {"apiGroups": ["coordination.k8s.io"], "resources": ["leases"], "verbs": ["create"]},
                    {"apiGroups": ["coordination.k8s.io"], "resources": ["leases"], "resourceNames": row["names"], "verbs": ["get", "patch", "update"]}]},
                {"apiVersion": "rbac.authorization.k8s.io/v1", "kind": "RoleBinding", "metadata": place, "subjects": [{"kind": "ServiceAccount", "name": s, "namespace": row["namespace"]} for s in row["service_accounts"]],
                 "roleRef": {"apiGroup": "rbac.authorization.k8s.io", "kind": "Role", "name": place["name"]}}]
    # The response marker adds no grants. Other selectors, including the dbt name label, can still permit traffic.
    out += [{"apiVersion": "networking.k8s.io/v1", "kind": "NetworkPolicy", "metadata": {"name": "response-quarantine", "namespace": namespace},
             "spec": {"podSelector": {"matchLabels": {"response": "quarantine"}}, "policyTypes": ["Ingress", "Egress"]}} for namespace in data["workload_namespaces"]]
    return out


def render(project, account, bootstrap_role, argocd_role, registry, environment):
    need(re.fullmatch(r"[0-9]{12}", account) and all(re.fullmatch(r"[A-Za-z0-9+=,.@_-]{1,64}", role) for role in (bootstrap_role, argocd_role))
         and bootstrap_role != argocd_role and re.fullmatch(r"[a-z0-9.-]+", registry) and environment in ("dev", "stg", "prod"), "input")
    data, images = catalog(project), f"{registry}/{project}-{environment}-ecr-"  # the repositories of kubernetes/addon-images.lock.json
    return {"apiVersion": "v1", "kind": "List", "items": [*(item for pair in policies(data, account, bootstrap_role, argocd_role, images) for item in pair), *access(data)]}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    for option in ("project", "account", "bootstrap-role", "argocd-role", "registry", "environment"):
        parser.add_argument("--" + option, required=True)
    arguments = parser.parse_args()
    print(json.dumps(render(arguments.project, arguments.account, arguments.bootstrap_role, arguments.argocd_role, arguments.registry, arguments.environment), indent=2))
