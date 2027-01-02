"""Synthetic manifests and readbacks against the add-on contracts. No chart is rendered and no cluster is read."""
import contextlib
import copy
import io
import json
from pathlib import Path
import re
import tempfile
import unittest

import addon_contract as contract

ROOT = Path(__file__).resolve().parents[2]
REGISTRY = "000000000000.dkr.ecr.ca-central-1.amazonaws.com"
IMAGE = f"{REGISTRY}/project-prod-ecr-cert-manager-controller@sha256:{'a' * 64}"


def workload(image=IMAGE, kind="Deployment", **metadata):
    return {"kind": kind, "metadata": {"name": "cert-manager", "namespace": "cert-manager", **metadata}, "spec": {"template": {"spec": {"containers": [{"image": image}]}}}}


def role(verbs, resources, kind="Role", namespace="cert-manager", **rule):
    return {"kind": kind, "metadata": {"name": "r", "namespace": namespace}, "rules": [{"apiGroups": [""], "resources": resources, "verbs": verbs, **rule}]}


class RenderedTests(unittest.TestCase):
    def findings(self, *items, name="cert-manager"):
        return contract.rendered(name, list(items), REGISTRY)

    def test_reviewed_render(self):
        lease = role(["get", "update", "patch"], ["leases"], resourceNames=["cert-manager-controller"])
        self.assertEqual(self.findings(workload(), lease, role(["create"], ["leases"])), [])

    def test_every_deviation_is_named(self):
        cases = {
            "hook": workload(annotations={"helm.sh/hook": "post-install"}), "image": workload("cgr.dev/chainguard/kubectl:latest"),
            "definition_outside_its_bundle": {"kind": "CustomResourceDefinition", "metadata": {"name": "x"}},
            "namespace_belongs_to_the_bootstrap": {"kind": "Namespace", "metadata": {"name": "x"}},
            "wide_write": role(["create"], ["leases"], namespace="kube-system"), "unnamed_lease": role(["delete"], ["leases"]),
            "api_service": {"kind": "APIService", "metadata": {"name": "v1beta1.metrics.k8s.io"}, "spec": {"insecureSkipTLSVerify": True}}}
        for word, item in cases.items():
            with self.subTest(word=word):
                self.assertTrue(any(row.startswith(word + ":") for row in self.findings(item)))
        self.assertIn("forbidden_text:cgr.dev/", self.findings(workload("cgr.dev/x@sha256:" + "a" * 64)))
        self.assertIn("wide_write:ClusterRole/r", self.findings(role(["update"], ["secrets"], kind="ClusterRole")))

    def test_a_pod_of_its_own_is_checked(self):
        for image, found in ((IMAGE, []), ("docker.io/library/busybox:1", ["image:docker.io/library/busybox:1"])):
            for group in ("containers", "initContainers"):
                pod = {"kind": "Pod", "metadata": {"name": "p", "namespace": "cert-manager"}, "spec": {"containers": [{"image": IMAGE}], group: [{"image": image}]}}
                self.assertEqual(self.findings(pod), found)

    def test_writes_stay_in_the_own_namespace(self):
        for namespace in ("kube-system", "istio-system", "project-app", "default", None):
            with self.subTest(namespace=namespace):
                self.assertEqual(self.findings(role(["patch"], ["configmaps"], namespace=namespace)), ["wide_write:Role/r"])
                self.assertEqual(self.findings(role(["get", "list", "watch"], ["configmaps"], namespace=namespace)), [])
        self.assertEqual(self.findings(role(["patch"], ["configmaps"])), [])

    def test_the_file_under_review_does_not_choose_its_registry(self):
        public = "registry.example.invalid/x@sha256:" + "a" * 64
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "render.json"
            path.write_text(json.dumps({"registry": "registry.example.invalid", "items": [workload(public)]}), encoding="utf-8")
            shown = io.StringIO()
            with contextlib.redirect_stdout(shown):
                self.assertEqual(contract.main(["rendered", "cert-manager", str(path), REGISTRY]), 3)
            self.assertEqual(json.loads(shown.getvalue())["findings"], ["image:" + public])
        for host in ("registry.example.invalid", REGISTRY + "/mirror", "", REGISTRY + ".example.invalid"):
            with self.subTest(host=host), self.assertRaisesRegex(ValueError, "registry"):
                contract.rendered("cert-manager", [], host)

    def test_metrics_server_needs_verified_tls(self):
        service = {"kind": "APIService", "metadata": {"name": "v1beta1.metrics.k8s.io"}, "spec": {"caBundle": "Q0E="}}
        self.assertEqual(self.findings(service, name="metrics-server"), [])
        for change in ({"insecureSkipTLSVerify": True}, {"caBundle": ""}):
            self.assertEqual(len(self.findings({**service, "spec": {**service["spec"], **change}}, name="metrics-server")), 1)
        insecure = workload()
        insecure["spec"]["template"]["spec"]["containers"][0]["args"] = ["--kubelet-insecure-tls"]
        self.assertIn("forbidden_text:--kubelet-insecure-tls", self.findings(insecure, name="metrics-server"))


class ReadyTests(unittest.TestCase):
    def state(self, name):
        row = contract.CONTRACTS["addons"][name]
        return {"definitions": dict.fromkeys(row["definitions"], True), "deployments": {n: [2, 2] for n in row["ready"].get("deployments", [])},
                "daemonsets": {n: [3, 3] for n in row["ready"].get("daemonsets", [])}, "endpoints": dict.fromkeys(row["ready"]["webhooks"], 2),
                "claims": {n: {"phase": "Bound", "class": "project-gp3-encrypted", "key_matches": True, "zone": "a", "node_zones": ["a", "b"]} for n in row.get("volumes", {}).get("claims", [])},
                "api_services": {row["api_service"]: True} if "api_service" in row else {}}

    def test_complete_state_of_every_addon(self):
        for name in contract.CONTRACTS["addons"]:
            with self.subTest(name=name):
                self.assertEqual(contract.ready(name, self.state(name)), [])
                self.assertNotEqual(contract.ready(name, {}), [])

    def test_partly_ready_is_not_ready(self):
        for change in ({"definitions": {}}, {"deployments": {"cert-manager": [1, 2], "cert-manager-cainjector": [2, 2], "cert-manager-webhook": [2, 2]}}, {"endpoints": {"cert-manager-webhook": 0}}):
            self.assertNotEqual(contract.ready("cert-manager", {**self.state("cert-manager"), **change}), [])

    def test_volume_problems(self):
        for change in ({"phase": "Pending"}, {"class": "gp2"}, {"key_matches": False}, {"zone": "d"}):
            state = copy.deepcopy(self.state("prometheus"))
            state["claims"]["prometheus"].update(change)
            self.assertEqual(contract.ready("prometheus", state), ["claim:prometheus"])


class LeftoverTests(unittest.TestCase):
    clean = {"applications": [], "projects": [], "resources": [], "capability": "DELETED", "access_entry": None}

    def test_order_of_the_removal(self):
        self.assertEqual(contract.leftovers(self.clean), [])
        self.assertIn("capability_deleted_before_the_cleanup", contract.leftovers({**self.clean, "resources": ["apps/Deployment/project-app/api"]}))
        self.assertEqual(contract.leftovers({**self.clean, "access_entry": "arn"}), ["access_entry_of_the_capability"])
        self.assertEqual(contract.leftovers({"applications": []}), ["readback_incomplete"])
        for state in ("ACTIVE", "DELETING", "DELETE_FAILED", "", None):
            with self.subTest(state=state):
                self.assertEqual(contract.leftovers({**self.clean, "capability": state}), ["capability_not_deleted"])
                self.assertEqual(contract.leftovers({**self.clean, "capability": state, "access_entry": "arn"}), ["capability_not_deleted", "access_entry_of_the_capability"])


class CommittedFileTests(unittest.TestCase):
    def read(self, path):
        return (ROOT / path).read_text(encoding="utf-8")

    def test_leases_and_namespaces_agree_with_the_access_table(self):
        table = json.loads(self.read("infra/catalog/cluster-access.json"))
        names = sorted(name for row in table["leases"].values() for name in row["names"])
        self.assertEqual(names, contract.CONTRACTS["addons"]["cert-manager"]["leases"])
        self.assertIn("namespace: cert-manager", self.read("kubernetes/addons/cert-manager/values.yaml").split("leaderElection:")[1][:80])

    def test_every_addon_with_values_has_a_contract(self):
        """kubernetes/tools/addon_values.py fills these values, and docs/cluster-protection.md asks for the comparison before use."""
        filled = {path.parent.name for path in (ROOT / "kubernetes/addons").glob("*/values.yaml") if "${image_" in path.read_text(encoding="utf-8")}
        self.assertIn("approver-policy", filled)
        self.assertEqual(filled - set(contract.CONTRACTS["addons"]), set())
        own = {"kind": "Role", "metadata": {"name": "cert-manager-approver-policy", "namespace": "cert-manager"}, "rules": [
            {"resources": ["leases"], "verbs": ["create"]}, {"resources": ["leases"], "verbs": ["get", "update"], "resourceNames": ["policy.cert-manager.io"]}]}
        self.assertEqual(contract.rendered("approver-policy", [own], REGISTRY), [])  # the role of the locked chart v0.29.0

    def test_one_identity_method(self):
        selection = json.loads(self.read("kubernetes/addons/privateca-issuer/m2a-selection.json"))
        self.assertEqual(selection["inputs"]["authentication"], contract.CONTRACTS["addons"]["privateca-issuer"]["identity"])
        self.assertNotIn("eks.amazonaws.com/role-arn", self.read("kubernetes/addons/privateca-issuer/values.yaml"))

    def test_metrics_server_values(self):
        text = self.read("kubernetes/addons/metrics-server/values.yaml")
        self.assertRegex(text, r"insecureSkipTLSVerify: false")
        self.assertNotIn("kubelet-insecure-tls", re.sub(r"#.*", "", text))
        self.assertEqual(json.loads(self.read("kubernetes/addons/metrics-server/m2a-selection.json"))["inputs"]["managed_by"], "protected-bootstrap")


if __name__ == "__main__":
    unittest.main()
