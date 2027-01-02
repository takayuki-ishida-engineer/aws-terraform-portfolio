"""Offline tests of the prevention rules: the committed source keeps them, and each weakening is found by name."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest import mock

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

    def copied(self, root, changes):
        """A tree with the module, its gate and the changes on top; the digest follows the changes when asked."""
        (_, row), = subject.CLOSED_ENTRANCES.items()
        for path in [*subject.terraform_files(ROOT / row["module"]), ROOT / row["gate"]]:
            target = root / path.relative_to(ROOT)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(path.read_bytes())
        for name, change in changes.items():
            target = root / name
            target.parent.mkdir(parents=True, exist_ok=True)
            text = target.read_text(encoding="utf-8") if target.exists() else ""
            target.write_text(change(text), encoding="utf-8")
            self.assertNotEqual(target.read_text(encoding="utf-8"), text)

    def test_the_exception_is_one_closed_entrance(self):
        (place, row), = subject.CLOSED_ENTRANCES.items()
        self.assertEqual(place, "infra/modules/dashboard_sign_in/main.tf#aws_cognito_user_pool_domain.operators")
        self.assertNotIn(place.split("#")[0], subject.PUBLIC_TYPES["aws_cognito_user_pool_domain"])
        self.assertTrue(subject.closed(ROOT, place))
        with tempfile.TemporaryDirectory() as directory:
            self.copied(Path(directory), {})
            self.assertEqual(subject.check(directory), [])
            second = 'resource "aws_cognito_user_pool_domain" "second" {\n}\n'
            self.copied(Path(directory), {"infra/modules/other/main.tf": lambda _: second})
            self.assertEqual(subject.check(directory), [("infra/modules/other/main.tf#aws_cognito_user_pool_domain.second", subject.UNREVIEWED)])

    def test_every_way_to_open_the_entrance_is_refused(self):
        (place, row), = subject.CLOSED_ENTRANCES.items()
        gate, module, access = row["gate"], row["module"], row["gate"].rsplit("/", 1)[0]
        call = 'module "x" {\n  source = "../../../../modules/dashboard_sign_in"\n}\n'

        def swap(old, new):
            return lambda text: text.replace(old, new)
        closing = 'condition     = var.operator_sign_in == null'
        changes = {
            "condition_true": {gate: swap(closing, "condition     = true")},
            "condition_wider": {gate: swap(closing, closing + ' || var.operator_sign_in.domain_prefix != ""')},
            "condition_in_a_comment": {gate: swap(closing, "# " + closing + "\n    condition     = true")},
            "validation_removed": {gate: lambda text: text[:text.index("  validation {")] + text[text.index("}\n\nmodule"):]},
            "gate_in_a_block_comment": {gate: lambda text: "/*\n" + text.split("module ")[0] + "*/\nmodule " + text.split("module ", 1)[1]},
            "default_value": {gate: swap("default     = null", 'default     = { grafana_host = "a", domain_prefix = "b" }')},
            "created_always": {gate: swap("for_each = var.operator_sign_in == null ? {} : ", "for_each = ")},
            "created_when_null": {gate: swap("== null ? {} : { this = var.operator_sign_in }", "== null ? { this = local.x } : {}")},
            "second_call_in_the_gate": {gate: lambda text: text + "\n" + call},
            "caller_in_prod": {"infra/services/prod/ca-central-1/other/main.tf": lambda _: call},
            "caller_in_dev": {"infra/services/dev/ca-central-1/other/main.tf": lambda _: call},
            "caller_in_a_stack": {"infra/stacks/other/main.tf.json": lambda _: json.dumps({"module": {"x": {"source": "../../modules/dashboard_sign_in"}}})},
            "caller_with_an_escape": {"infra/services/prod/ca-central-1/other/main.tf": lambda _: call.replace("dashboard_", "dashboard\\u005f")},
            "override_of_the_variable": {access + "/override.tf": lambda _: 'variable "operator_sign_in" {\n  default = {}\n}\n'},
            "override_of_the_call": {access + "/x_override.tf": lambda _: 'module "dashboard_sign_in" {\n  for_each = { a = 1 }\n}\n'},
            "module_changed": {module + "/variables.tf": lambda text: text + "\n"},
            "module_file_added": {module + "/more.tf": lambda _: "locals {}\n"},
        }
        for name, change in changes.items():
            for pinned_again in (False, True):
                harmless = pinned_again and name in ("module_changed", "module_file_added")
                with self.subTest(name, pinned_again=pinned_again), tempfile.TemporaryDirectory() as directory:
                    self.copied(Path(directory), change)
                    # Even a new digest does not open an entrance whose gate no longer refuses every value.
                    again = {**row, "sha256": subject.entrance_digest(Path(directory), row)} if pinned_again else row
                    with mock.patch.dict(subject.CLOSED_ENTRANCES, {place: again}):
                        self.assertEqual(subject.check(directory), [] if harmless else [(place, subject.UNREVIEWED)])
        with self.subTest("symbolic_link"), tempfile.TemporaryDirectory() as directory:
            self.copied(Path(directory), {})
            (Path(directory) / "infra/modules/alias").symlink_to("dashboard_sign_in", target_is_directory=True)
            self.assertIn((place, subject.UNREVIEWED), subject.check(directory))
        # An earlier `terraform init` with a provider cache leaves links in the same tree. Only that exact place is accepted.
        provider = "infra/modules/vpc/.terraform/providers/registry.terraform.io/hashicorp/aws/6.72.0/linux_amd64"
        for link, accepted in ((provider, True), (provider.replace("/providers/", "/modules/"), False), ("infra/modules/vpc/.terraform/providers", False),
                               (provider.replace("/.terraform/", "/"), False), ("infra/modules/vpc/.terraform", False)):
            with self.subTest("working_directory_link", link=link), tempfile.TemporaryDirectory() as directory:
                self.copied(Path(directory), {})
                target = Path(directory) / link
                target.parent.mkdir(parents=True)
                target.symlink_to(Path(directory) / "infra/modules/dashboard_sign_in", target_is_directory=True)
                self.assertEqual(subject.check(directory), [] if accepted else [(place, subject.UNREVIEWED)])
        with self.subTest("gate_removed"), tempfile.TemporaryDirectory() as directory:
            self.copied(Path(directory), {})
            (Path(directory) / gate).unlink()
            self.assertEqual(subject.check(directory), [(place, subject.UNREVIEWED)])

    def test_a_public_type_in_another_form_is_found(self):
        for text in ('resource aws_cognito_user_pool_domain x {\n}\n', 'resource  "aws_cognito_user_pool_domain" "x" {\n}\n',
                     'resource "aws_cognito_user_pool_domain" "x" { domain = "a" }\n', '/* a */ resource "aws_cognito_user_pool_domain" "x" {\n}\n'):
            with self.subTest(text):
                self.assertEqual(self.reasons(text), ["declaration not readable"])

    def test_bucket_public_access_block(self):
        block = ("resource \"aws_s3_bucket_public_access_block\" \"x\" {\n  block_public_acls = true\n  block_public_policy = true\n"
                 "  ignore_public_acls = true\n  restrict_public_buckets = true\n}\n")
        self.assertEqual(self.reasons(block), [])
        self.assertEqual(self.reasons(block.replace("block_public_policy = true", "block_public_policy = false")), ["public access block is incomplete"])


if __name__ == "__main__":
    unittest.main()
