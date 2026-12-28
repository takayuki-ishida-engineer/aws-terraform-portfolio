"""The exclusion guard on this repository and on one wrong line per excluded service."""
import json
import unittest

import excluded_services as guard

DOCUMENT = json.loads((guard.ROOT / guard.CATALOG).read_text(encoding="utf-8"))
WRONG = {
    "OPA and Conftest": "run: conftest test plan.json",
    "Glue ETL, crawlers, EMR on EC2 and on EKS": 'resource "aws_glue_crawler" "x" {',
    "Cluster Autoscaler": "image: registry.k8s.io/autoscaling/cluster-autoscaler:v1",
    "Application Signals rights": '"application-signals:StartDiscovery"',
    "CloudWatch dashboards": 'resource "aws_cloudwatch_dashboard" "x" {',
    "Amazon Managed Grafana": 'resource "aws_grafana_workspace" "x" {',
    "X-Ray SDK and daemon": "aws-xray-sdk==2.0",
    "DevOps Guru and Bedrock": '"bedrock:InvokeModel"',
    "Redshift provisioned, MSK Serverless": 'resource "aws_redshift_cluster" "x" {',
    "Athena": 'resource "aws_athena_workgroup" "x" {',
    "Detective, QuickSight, Firewall Manager, OpsCenter, Incident Manager, Resilience Hub, FIS": 'resource "aws_fms_policy" "x" {',
}


class ExclusionTests(unittest.TestCase):
    def test_repository(self):
        self.assertEqual(guard.problems(DOCUMENT, guard.texts()), [])

    def test_every_rule_finds_its_service(self):
        for row in DOCUMENT["excluded"]:
            with self.subTest(name=row["name"]):
                if "text" in row:
                    self.assertEqual(len(guard.problems(DOCUMENT, {"infra/modules/new/main.tf": WRONG[row["name"]]})), 1)
                for form in row.get("files", []):
                    self.assertEqual(guard.problems(DOCUMENT, {form.replace("*", "infra/policy/a"): ""}), [f"{row['name']}: file {form.replace('*', 'infra/policy/a')}"])

    def test_allowed_places_have_a_reason_and_exist(self):
        for row in DOCUMENT["excluded"]:
            for place, reason in row.get("allowed", {}).items():
                self.assertTrue((guard.ROOT / place).exists() and len(reason) > 20, place)

    def test_an_allowed_place_does_not_open_the_rest(self):
        text = 'resource "aws_grafana_workspace" "x" {'
        self.assertEqual(guard.problems(DOCUMENT, {"infra/modules/managed_grafana/main.tf": text}), [])
        self.assertEqual(len(guard.problems(DOCUMENT, {"infra/services/prod/ca-central-1/observability/x.tf": text})), 1)


if __name__ == "__main__":
    unittest.main()
