"""The committed manifests open exactly the reviewed connections, and every wider form is found."""
import json
import unittest

import app_connections as connections

MESH, POLICY = "kubernetes/apps/sample-api/base/mesh.yaml", "kubernetes/apps/sample-api/base/networkpolicy.yaml"


class ConnectionTests(unittest.TestCase):
    def changed(self, path, old, new):
        text = (connections.ROOT / path).read_text(encoding="utf-8")
        self.assertIn(old, text)
        return connections.check(change={path: text.replace(old, new)})

    def test_committed_manifests(self):
        self.assertEqual(connections.check(), [])

    def test_wider_connections_are_found(self):
        self.assertTrue(self.changed(POLICY, "port: 8080", "port: 9090"))
        self.assertTrue(self.changed(POLICY, "port: 5432", "port: 3306"))
        self.assertTrue(self.changed(MESH, "/ns/${project}-ingress/sa/${project}-gateway", "/ns/*/sa/*"))
        self.assertTrue(self.changed(MESH, "- \"${project}-ingress/${project}-backend\"", "- mesh"))
        self.assertTrue(self.changed(MESH, "- \"8080\"", "- \"*\""))
        dbt = "kubernetes/apps/data-workloads/dbt-cronjob.template.yaml"
        for port in (53, 443, 15012):
            with self.subTest(added=port):
                self.assertEqual(self.changed(dbt, "          port: 5439", f"          port: 5439\n        - protocol: TCP\n          port: {port}"),
                                 [f"data-workloads: egress ports missing [] extra [{port}]"])
        self.assertEqual(self.changed(dbt, "        - protocol: TCP\n          port: 443\n", ""), ["data-workloads: egress ports missing [443] extra []"])

    def test_an_optional_connection_opens_its_port_only(self):
        self.assertTrue(self.changed("kubernetes/apps/sample-api/components/streaming/networkpolicy.yaml", "port: 9098", "port: 9092"))

    def test_pod_identity_needs_its_agent_and_its_account(self):
        dbt = "kubernetes/apps/data-workloads/dbt-cronjob.template.yaml"
        for path in (POLICY, dbt):
            with self.subTest(path):
                self.assertTrue(self.changed(path, "cidr: 169.254.170.23/32", "cidr: 169.254.169.254/32"))
                self.assertTrue(self.changed(path, "cidr: 169.254.170.23/32", "cidr: 169.254.0.0/16"))
                self.assertTrue(self.changed(path, "port: 80\n", "port: 81\n"))
        rule = "    - to:\n        - ipBlock:\n            cidr: 169.254.170.23/32\n      ports:\n        - protocol: TCP\n          port: 80\n"
        self.assertIn("sample-api: Pod Identity agent", self.changed(POLICY, rule, ""))
        self.assertIn("sample-api: Pod Identity agent",
                      self.changed(POLICY, "port: 5432", "port: 5432\n        - protocol: TCP\n          port: 80"))
        workload = "kubernetes/apps/sample-api/base/deployment.yaml"
        self.assertEqual(self.changed(workload, "${project}-application", "${project}-sample-api"), ["sample-api: service account"])

    def test_contract_is_separate_and_closed(self):
        data = json.loads((connections.ROOT / "infra/catalog/app-connections.json").read_text(encoding="utf-8"))
        self.assertEqual((data["schema"], data["status"]), ("app-connection-v1", "BLOCKED"))
        self.assertTrue(all(app["not_tested_live"] for app in data["apps"].values()))


if __name__ == "__main__":
    unittest.main()
