"""The rendered policies against good and bad requests, evaluated by cicd/contracts/cel.py. No cluster is contacted."""
import copy
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "cicd/contracts"))
import cel  # noqa: E402

import render_admission as render  # noqa: E402

ACCOUNT, REGISTRY, DIGEST = "000000000000", "000000000000.dkr.ecr.ca-central-1.amazonaws.com", "@sha256:" + "a" * 64
ROLES = ("project-prod-role-bootstrap", "project-prod-role-argocd")
ITEMS = render.render("project", ACCOUNT, *ROLES, REGISTRY, "prod")["items"]
POLICIES = [(ITEMS[i], ITEMS[i + 1]) for i in range(0, len(ITEMS), 2) if ITEMS[i]["kind"] == "ValidatingAdmissionPolicy"]
BOOTSTRAP = f"arn:aws:sts::{ACCOUNT}:assumed-role/project-prod-role-bootstrap/run"
ARGO = f"arn:aws:sts::{ACCOUNT}:assumed-role/project-prod-role-argocd/capability"
WORKLOAD = {"policy.sigstore.dev/include": "true", "pod-security.kubernetes.io/enforce": "restricted", "kubernetes.io/metadata.name": "project-app"}


def ask(**request):
    return cel.judge(POLICIES, **request)


class NamespaceTests(unittest.TestCase):
    def test_argocd_cannot_use_its_namespace_rights(self):
        space = {"metadata": {"name": "project-app", "labels": WORKLOAD}}
        for operation in ("CREATE", "DELETE"):
            self.assertEqual(ask(resource="namespaces", operation=operation, user=ARGO, name="project-app", object=space, old=space), ["protected-namespaces"])
        self.assertEqual(ask(resource="namespaces", operation="CREATE", user=BOOTSTRAP, object=space), [])

    def test_security_labels_cannot_change(self):
        old = {"metadata": {"labels": WORKLOAD}}
        self.assertEqual(ask(resource="namespaces", operation="UPDATE", user=ARGO, object={"metadata": {"labels": {**WORKLOAD, "team": "x"}}}, old=old), [])
        for change in ({"pod-security.kubernetes.io/enforce": "privileged"}, {"policy.sigstore.dev/include": "false"}, {"pod-security.kubernetes.io/warn": "baseline"}):
            self.assertEqual(ask(resource="namespaces", operation="UPDATE", user=ARGO, object={"metadata": {"labels": {**WORKLOAD, **change}}}, old=old), ["protected-namespaces"])
        for labels in ({}, {"labels": {"team": "x"}}):
            self.assertEqual(ask(resource="namespaces", operation="UPDATE", user=ARGO, object={"metadata": labels}, old=old), ["protected-namespaces"])

    def test_the_addon_manager_creates_only_its_own_namespaces(self):
        space = {"metadata": {"labels": {}}}
        self.assertEqual(ask(resource="namespaces", operation="CREATE", user=render.ADDON_MANAGER, name="amazon-guardduty", object=space), [])
        for name in ("other", "amazon-cloudwatch"):
            self.assertEqual(ask(resource="namespaces", operation="CREATE", user=render.ADDON_MANAGER, name=name, object=space), ["protected-namespaces"])
        self.assertEqual(ask(resource="namespaces", operation="CREATE", user=ARGO, name="argocd", object=space), [])

    def test_definitions_have_one_writer(self):
        request = {"resource": "customresourcedefinitions", "group": "apiextensions.k8s.io", "operation": "CREATE", "object": {}}
        self.assertEqual(ask(user=ARGO, **request), ["protected-definitions"])
        self.assertEqual(ask(user=BOOTSTRAP, **request) + ask(user=render.ADDON_MANAGER, **request), [])
        self.assertEqual(ask(user=ARGO, name="applications.argoproj.io", **request), [])
        self.assertEqual(ask(user=ARGO.replace("argocd", "other"), name="applications.argoproj.io", **request), ["protected-definitions"])


class ArgoTests(unittest.TestCase):
    def application(self, **spec):
        return {"kind": "Application", "spec": {"project": "workloads", "source": {"repoURL": "https://example.invalid/repo"}, **spec}}

    def test_only_the_project_workloads(self):
        request = {"resource": "applications", "group": "argoproj.io", "operation": "CREATE", "user": ARGO, "namespace": "argocd"}
        self.assertEqual(ask(object=self.application(), **request), [])
        for bad in (self.application(project="default"), self.application(sources=[]), self.application(source={"plugin": {"name": "x"}}), {"kind": "Application", "spec": {"project": "workloads"}}):
            self.assertEqual(ask(object=bad, **request), ["argocd-applications"])
        self.assertEqual(ask(object=self.application(), **{**request, "namespace": "project-app"}), ["argocd-applications"])
        self.assertEqual(ask(object={"kind": "ApplicationSet", "spec": {}}, **{**request, "resource": "applicationsets"}), ["argocd-applications"])

    def test_projects_belong_to_the_bootstrap(self):
        request = {"resource": "appprojects", "group": "argoproj.io", "namespace": "argocd", "object": {"kind": "AppProject", "spec": {}}}
        for operation in ("CREATE", "UPDATE", "DELETE"):
            self.assertEqual(ask(user=ARGO, operation=operation, **request), ["argocd-applications"])
            self.assertEqual(ask(user=BOOTSTRAP, operation=operation, **request), [])
        self.assertEqual(ask(user=ARGO, operation="CREATE", name="default", **request), [])


class WorkloadTests(unittest.TestCase):
    def test_no_interactive_access(self):
        for resource in ("pods/exec", "pods/attach", "pods/portforward"):
            self.assertEqual(ask(resource=resource, operation="CONNECT", user=BOOTSTRAP, labels=WORKLOAD), ["workload-subresources"])
            self.assertEqual(ask(resource=resource, operation="CONNECT", user="person", groups=[render.BREAK_GLASS], labels=WORKLOAD), [])
        self.assertEqual(ask(resource="pods/ephemeralcontainers", operation="UPDATE", user=ARGO, labels=WORKLOAD), ["workload-subresources"])

    def test_responder_changes_two_labels_or_a_node_flag(self):
        pod = {"kind": "Pod", "metadata": {"labels": {"app": "api", "version": "1"}}, "spec": {"nodeName": "n"}}
        good = {**pod, "metadata": {"labels": {"app": "quarantined-api", "version": "1", "response": "quarantine"}}}
        request = {"operation": "UPDATE", "user": "person", "groups": [render.RESPONDERS], "labels": WORKLOAD}
        self.assertEqual(ask(resource="pods", object=good, old=pod, **request), [])
        for bad in ({**good, "spec": {"nodeName": "other"}}, {**pod, "metadata": {"labels": {"app": "api", "version": "2", "response": "quarantine"}}},
                    {**pod, "metadata": {"labels": {"app": "api", "response": "quarantine"}}}, {**pod, "metadata": {"labels": {"app": "x", "version": "1"}}}):
            self.assertEqual(ask(resource="pods", object=bad, old=pod, **request), ["responder-scope"])
        node = {"kind": "Node", "metadata": {"labels": {"zone": "a"}}, "spec": {"providerID": "aws:///i-1"}}
        self.assertEqual(ask(resource="nodes", object={**node, "spec": {"providerID": "aws:///i-1", "unschedulable": True}}, old=node, **request), [])
        for bad in ({**node, "metadata": {"labels": {"zone": "b"}}}, {**node, "spec": {"providerID": "aws:///i-1", "taints": [{"key": "x"}]}}):
            self.assertEqual(ask(resource="nodes", object=bad, old=node, **request), ["responder-scope"])
        cordoned = {**node, "spec": {**node["spec"], "unschedulable": True}}
        for resource, old, allowed in (("pods", pod, good), ("nodes", node, cordoned)):
            for field, value in (("annotations", {"a": "b"}), ("finalizers", ["example.invalid/x"]), ("ownerReferences", [{"kind": "ReplicaSet", "name": "x"}])):
                with self.subTest(resource=resource, field=field):
                    after, before = [{**row, "metadata": {**row["metadata"], field: value}} for row in (allowed, old)]
                    self.assertEqual(ask(resource=resource, object=after, old=old, **request), ["responder-scope"])
                    self.assertEqual(ask(resource=resource, object=allowed, old=before, **request), ["responder-scope"])
                    self.assertEqual(ask(resource=resource, object=after, old=before, **request), [])
        for field, value in (("podCIDR", "192.0.2.0/24"), ("podCIDRs", ["192.0.2.0/24"]), ("configSource", {}), ("externalID", "x"), ("taints", []), ("providerID", "aws:///i-2")):
            with self.subTest(field=field):
                self.assertEqual(ask(resource="nodes", object={**cordoned, "spec": {**cordoned["spec"], field: value}}, old=node, **request), ["responder-scope"])
        self.assertEqual(ask(resource="pods", object=pod, old=good, operation="UPDATE", user="controller"), [])


class AgentTests(unittest.TestCase):
    def spec(self, **changes):
        return {"serviceAccountName": "istio-cni", "containers": [{"image": f"{REGISTRY}/project-prod-ecr-install-cni{DIGEST}", "volumeMounts": [{"name": "bin"}, {"name": "proc", "readOnly": True}]}],
                "volumes": [{"name": "bin", "hostPath": {"path": "/opt/cni/bin"}}, {"name": "proc", "hostPath": {"path": "/proc"}}], **changes}

    def daemonset(self, user=BOOTSTRAP, name="istio-cni-node", **changes):
        return ask(resource="daemonsets", group="apps", operation="CREATE", user=user, labels={"kubernetes.io/metadata.name": "istio-cni-system"},
                   object={"kind": "DaemonSet", "metadata": {"name": name}, "spec": {"template": {"spec": self.spec(**changes)}}})

    def test_own_agent_is_exact(self):
        self.assertEqual(self.daemonset(), [])
        container = self.spec()["containers"][0]
        bad = [{"user": ARGO}, {"name": "other"}, {"serviceAccountName": "default"}, {"containers": [{**container, "image": "docker.io/istio/install-cni:1"}]},
               {"containers": [{**container, "image": f"{REGISTRY}/project-prod-ecr-install-cni:latest"}]}, {"containers": [{**container, "image": f"{REGISTRY}/install-cni{DIGEST}"}]},
               {"containers": [{**container, "image": f"{REGISTRY}/project-dev-ecr-install-cni{DIGEST}"}]}, {"initContainers": [{"image": "busybox"}]},
               {"volumes": [{"name": "bin", "hostPath": {"path": "/"}}]}, {"containers": [{**container, "volumeMounts": [{"name": "proc"}]}]}]
        for change in bad:
            with self.subTest(change=change):
                self.assertEqual(self.daemonset(**change), ["system-agent-istio-cni"])

    def test_the_image_is_named_like_the_repository_of_the_lock(self):
        registry = json.loads((ROOT / "kubernetes/addon-images.lock.json").read_text(encoding="utf-8"))["registry"]
        self.assertEqual(registry, {**registry, "host": "${account_id}.dkr.ecr.ca-central-1.amazonaws.com", "repository": "${project}-dev-ecr-${purpose}"})
        for environment in ("dev", "stg", "prod"):
            text = json.dumps(render.render("project", ACCOUNT, *ROLES, REGISTRY, environment))
            self.assertIn(f"'{REGISTRY}/project-{environment}-ecr-install-cni@sha256:'", text)
        for host, environment in ((REGISTRY + "/mirror", "prod"), (REGISTRY, "test")):
            with self.assertRaises(ValueError):
                render.render("project", ACCOUNT, *ROLES, host, environment)

    def test_other_objects_in_a_privileged_namespace_are_refused(self):
        labels = {"kubernetes.io/metadata.name": "istio-cni-system"}
        for resource, group, kind in (("deployments", "apps", "Deployment"), ("jobs", "batch", "Job"), ("cronjobs", "batch", "CronJob")):
            self.assertEqual(ask(resource=resource, group=group, operation="CREATE", user=BOOTSTRAP, labels=labels, object={"kind": kind, "spec": {}}), ["system-agent-istio-cni"])
        pod = {"kind": "Pod", "metadata": {"ownerReferences": [{"kind": "DaemonSet", "name": "istio-cni-node"}]}, "spec": self.spec()}
        self.assertEqual(ask(resource="pods", operation="CREATE", user=render.DAEMON_SETS, labels=labels, object=pod), [])
        for user, metadata in ((BOOTSTRAP, pod["metadata"]), (render.DAEMON_SETS, {}), (render.DAEMON_SETS, {"ownerReferences": [{"kind": "DaemonSet", "name": "other"}]})):
            self.assertEqual(ask(resource="pods", operation="CREATE", user=user, labels=labels, object={**pod, "metadata": metadata}), ["system-agent-istio-cni"])

    def test_managed_agent_has_one_writer(self):
        labels = {"kubernetes.io/metadata.name": "amazon-guardduty"}
        agent = {"kind": "DaemonSet", "metadata": {"name": "aws-guardduty-agent"}, "spec": {"template": {"spec": {"serviceAccountName": "aws-guardduty-agent"}}}}
        self.assertEqual(ask(resource="daemonsets", group="apps", operation="CREATE", user=render.ADDON_MANAGER, labels=labels, object=agent), [])
        self.assertEqual(ask(resource="daemonsets", group="apps", operation="CREATE", user=ARGO, labels=labels, object=agent), ["system-agent-guardduty"])


class AccessTests(unittest.TestCase):
    def test_table_stays_narrow(self):
        data = render.catalog("project")
        for group, rule in (("portfolio:mwaa-dbt", {"apiGroups": [""], "resources": ["secrets"], "verbs": ["get"]}), ("portfolio:mwaa-dbt", {"apiGroups": ["*"], "resources": ["pods"], "verbs": ["get"]}),
                            ("portfolio:auditors", {"apiGroups": [""], "resources": ["pods"], "verbs": ["delete"]}), ("portfolio:incident-responders", {"apiGroups": [""], "resources": ["pods/exec"], "verbs": ["create"]})):
            changed = copy.deepcopy(data)
            changed["groups"][group]["rules"].append(rule)
            with self.subTest(rule=rule), self.assertRaises(ValueError):
                render.check(changed)
        changed = copy.deepcopy(data)
        changed["groups"]["portfolio:mwaa-dbt"]["namespaces"] = ["kube-system"]
        with self.assertRaises(ValueError):
            render.check(changed)
        changed = copy.deepcopy(data)
        changed["leases"]["cert-manager"]["namespace"] = "kube-system"
        with self.assertRaises(ValueError):
            render.check(changed)

    def test_mwaa_reaches_one_namespace_and_no_service_account(self):
        rows = [item for item in ITEMS if item["metadata"]["name"] == "portfolio-mwaa-dbt"]
        self.assertEqual([(row["kind"], row["metadata"]["namespace"]) for row in rows], [("Role", "project-data"), ("RoleBinding", "project-data")])
        self.assertEqual({resource for rule in rows[0]["rules"] for resource in rule["resources"]}, {"pods", "pods/log", "events"})

    def test_namespaces_equal_the_workload_contract(self):
        contract = json.loads((ROOT / "kubernetes/gitops/projects/m2a-workloads.json").read_text(encoding="utf-8"))
        committed = json.loads(render.CATALOG.read_text(encoding="utf-8"))
        self.assertEqual(committed["workload_namespaces"], contract["allowed_workload_namespaces"])
        self.assertEqual({p["metadata"]["name"] for p, _ in POLICIES} | {"argo-workload-destinations"} >= set(committed["granted_by_aws"]["argocd-capability"]["limited_by"]), True)

    def test_quarantine_has_no_allow_rule(self):
        rows = [item for item in ITEMS if item["kind"] == "NetworkPolicy"]
        self.assertEqual([(row["metadata"]["namespace"], sorted(row["spec"])) for row in rows], [("project-app", ["podSelector", "policyTypes"]), ("project-data", ["podSelector", "policyTypes"])])


class EvaluatorTests(unittest.TestCase):
    def test_unknown_language_is_refused(self):
        for text in ("a +", "f(x)", "'a'.reverse()", "a.b", "1"):
            with self.subTest(text=text), self.assertRaises(cel.CelError):
                cel.evaluate(text, a={})

    def test_known_language(self):
        self.assertTrue(cel.evaluate("has(a.b) && a.b in ['x', 'y'] && size(a.c) == 2 && !(a.c.exists(v, v == 3)) && a.c[0] == 1", a={"b": "x", "c": [1, 2]}))
        self.assertFalse(cel.evaluate("a.b == 'x' ? a.c.all(v, v == 1) : true", a={"b": "x", "c": [1, 2]}))


if __name__ == "__main__":
    unittest.main()
