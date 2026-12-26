"""Offline tests of the prevention rules: the committed source keeps them, and each weakening is found by name."""
import json
from pathlib import Path
import unittest

import source_prevention as subject

ROOT = Path(__file__).resolve().parents[2]
TEMPLATE = '''resource "aws_launch_template" "this" {
  metadata_options {
    http_tokens                 = "required"
    http_put_response_hop_limit = 1
  }
  network_interfaces {
    associate_public_ip_address = false
  }
}
'''


class SourcePreventionTests(unittest.TestCase):
    def reasons(self, text, path="infra/modules/sample/main.tf"):
        return [reason for _, reason in subject.terraform(path, text)]

    def test_committed_source_keeps_every_rule(self):
        self.assertEqual(subject.check(ROOT), [])

    def test_metadata_service_on_every_creation_path(self):
        self.assertEqual(self.reasons(TEMPLATE), [])
        for change in (("\"required\"", "\"optional\""), ("hop_limit = 1", "hop_limit = 2"), ("    http_tokens                 = \"required\"\n", "")):
            with self.subTest(change[0]):
                self.assertEqual(self.reasons(TEMPLATE.replace(*change)), ["IMDSv2 with one hop is missing"])
        body = {"metadata_options": {"http_tokens": "required", "http_put_response_hop_limit": 1}}
        document = {"resource": {"aws_launch_template": {"this": body}}}
        self.assertEqual(self.reasons(json.dumps(document), "infra/modules/sample/main.tf.json"), [])
        body["metadata_options"]["http_tokens"] = "optional"
        self.assertEqual(len(self.reasons(json.dumps(document), "infra/modules/sample/main.tf.json")), 1)
        node = {"spec": {"associatePublicIPAddress": False, "metadataOptions": {"httpTokens": "required", "httpPutResponseHopLimit": 1}}}
        self.assertEqual(subject.node_class("x", node), [])
        node["spec"]["metadataOptions"]["httpPutResponseHopLimit"] = 2
        self.assertEqual(len(subject.node_class("x", node)), 1)
        packer = 'imds_support = "v2.0"\nhttp_tokens = "required"\nhttp_put_response_hop_limit = 1\n'
        self.assertEqual(subject.image("x", packer), [])
        self.assertEqual(len(subject.image("x", packer.replace("v2.0", ""))), 1)

    def test_long_term_credentials_and_secret_values(self):
        for kind in ("aws_iam_user", "aws_iam_access_key", "aws_iam_service_specific_credential", "aws_secretsmanager_secret_version", "aws_key_pair"):
            with self.subTest(kind):
                self.assertEqual(self.reasons(f'resource "{kind}" "x" {{\n}}\n'), [subject.FORBIDDEN_TYPES[kind]])
        self.assertEqual(self.reasons('resource "aws_eks_addon" "x" {\n  addon_name = "aws-guardduty-agent"\n}\n'), ["GuardDuty manages its own agent"])

    def test_public_entrances(self):
        api = 'resource "aws_apigatewayv2_api" "x" {\n}\n'
        self.assertEqual(self.reasons(api), ["public entrance without a review"])
        self.assertEqual(self.reasons(api, "infra/modules/api_gateway_http/main.tf"), [])
        self.assertEqual(self.reasons(TEMPLATE.replace("ip_address = false", "ip_address = true")), ["associate_public_ip_address must be false"])
        self.assertEqual(self.reasons('resource "aws_db_instance" "x" {\n  publicly_accessible = true\n}\n'), ["publicly_accessible must be false"])
        self.assertEqual(self.reasons('resource "aws_msk_cluster" "x" {\n  public_access {\n    type = "SERVICE_PROVIDED_EIPS"\n  }\n}\n'),
                         ["broker public access must be DISABLED"])

    def test_bucket_public_access_block(self):
        block = ("resource \"aws_s3_bucket_public_access_block\" \"x\" {\n  block_public_acls = true\n  block_public_policy = true\n"
                 "  ignore_public_acls = true\n  restrict_public_buckets = true\n}\n")
        self.assertEqual(self.reasons(block), [])
        self.assertEqual(self.reasons(block.replace("block_public_policy = true", "block_public_policy = false")), ["public access block is incomplete"])


if __name__ == "__main__":
    unittest.main()
