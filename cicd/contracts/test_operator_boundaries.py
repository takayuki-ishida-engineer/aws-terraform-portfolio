"""Offline tests of the operator scripts: bucket owner before any move of State, endpoints, proxies and the offline console."""
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts/local-workflow"))
import preflight  # noqa: E402
import run  # noqa: E402

OWNER, FOREIGN, BUCKET = "444455556666", "777788889999", "sample-dev-s3-tfstate"
BLOCK = {"PublicAccessBlockConfiguration": dict.fromkeys(("BlockPublicAcls", "IgnorePublicAcls", "BlockPublicPolicy", "RestrictPublicBuckets"), True)}


class FakeS3:
    """Answers like S3 with an expected owner: another owner gets nothing."""

    def __init__(self, owner):
        self.owner, self.calls = owner, []

    def __call__(self, aws, arguments, env):
        self.calls.append(arguments)
        if "--expected-bucket-owner" not in arguments or arguments[arguments.index("--expected-bucket-owner") + 1] != self.owner:
            return None
        return {"Status": "Enabled"} if arguments[1] == "get-bucket-versioning" else BLOCK


class OperatorBoundaryTests(unittest.TestCase):
    def test_every_bucket_read_names_the_expected_owner(self):
        for owner, expected in ((OWNER, []), (FOREIGN, ["state_bucket_unavailable"])):
            with self.subTest(owner), mock.patch.object(preflight, "run_aws", FakeS3(owner)) as aws:
                self.assertEqual(preflight.state_bucket_findings(BUCKET, "aws", {}, OWNER), expected)
                self.assertTrue(aws.calls)
                self.assertTrue(all("--expected-bucket-owner" in call for call in aws.calls))

    def test_state_never_moves_into_a_foreign_bucket(self):
        with TemporaryDirectory() as folder:
            root, steps = Path(folder), []
            (root / preflight.BACKEND_OVERRIDE).write_text("terraform {}\n", encoding="utf-8")
            with mock.patch.object(preflight, "run_aws", FakeS3(FOREIGN)), mock.patch.object(preflight, "local_file_findings", return_value=[]), \
                    mock.patch.object(preflight, "local_value", side_effect=lambda _, name: OWNER if name == "aws_account_id" else "sample"), \
                    mock.patch.object(preflight, "backend_state", return_value=({"bucket": BUCKET}, [])), \
                    mock.patch.object(preflight, "automation_refusal", return_value=None), mock.patch.object(preflight, "caller_findings", return_value=[]), \
                    mock.patch.object(run, "terraform_step", side_effect=lambda *arguments, **_: steps.append(arguments)):
                self.assertEqual(run.migrate_state("network", root, "terraform", "aws", {}, lambda text: None, {"bucket": BUCKET}), 1)
            self.assertEqual(steps, [])

    def test_terraform_ignores_endpoints_of_the_shared_configuration(self):
        with TemporaryDirectory() as folder:
            clean = preflight.terraform_environment(folder, {"PATH": "/usr/bin:/bin", "HOME": folder})
            self.assertEqual(clean["AWS_IGNORE_CONFIGURED_ENDPOINT_URLS"], "true")
            for name, value, reason in (("AWS_ENDPOINT_URL", "https://endpoint.example.invalid", "override"),
                                        ("AWS_ENDPOINT_URL_S3", "https://endpoint.example.invalid", "override"),
                                        ("AWS_IGNORE_CONFIGURED_ENDPOINT_URLS", "false", "endpoint")):
                with self.subTest(name), self.assertRaisesRegex(preflight.Rejected, "terraform_environment_" + reason):
                    preflight.terraform_environment(folder, {name: value})

    def test_a_proxy_is_checked_on_its_own(self):
        with TemporaryDirectory() as folder:
            self.assertEqual(preflight.terraform_environment(folder, {"HTTPS_PROXY": "http://proxy.example.invalid:3128"})["HTTPS_PROXY"], "http://proxy.example.invalid:3128")
            for value in ("http://name:word@proxy.example.invalid:3128", "socks5://proxy.example.invalid:1080", "proxy.example.invalid"):
                with self.subTest(value), self.assertRaisesRegex(preflight.Rejected, "terraform_environment_proxy"):
                    preflight.terraform_environment(folder, {"HTTPS_PROXY": value})

    def test_the_offline_console_has_no_way_out(self):
        with TemporaryDirectory() as folder:
            tool, root = Path(folder) / "terraform", Path(folder) / "root"
            root.mkdir()
            (root / "variables.tf").write_text('variable "project" {\n  type = string\n}\n', encoding="utf-8")
            tool.write_text("#!/bin/sh\n", encoding="utf-8")
            tool.chmod(0o755)
            seen = {}

            def start(arguments, **options):
                seen.update(options["env"], executable=arguments[0])
                return mock.Mock(returncode=0, stdout='"e30="\n', stderr="")

            with mock.patch.object(preflight.subprocess, "run", side_effect=start), self.assertRaises(preflight.PreflightError):
                preflight.effective_values(root, str(tool), {"PATH": "/usr/bin:/bin", "HTTPS_PROXY": "http://proxy.example.invalid:3128"})
            self.assertEqual({seen["HTTPS_PROXY"], seen["HTTP_PROXY"]}, {"http://127.0.0.1:9"})
            self.assertEqual(seen["executable"], str(tool.resolve()))
            for mode in (0o777, 0o775):
                tool.chmod(mode)
                with self.subTest(oct(mode)), self.assertRaisesRegex(preflight.PreflightError, "offline_console_executable"):
                    preflight.effective_values(root, str(tool), {"PATH": "/usr/bin:/bin"})

    def test_a_weaker_plan_is_refused_before_the_approval(self):
        change = {"actions": ["update"], "before": {"kms_key_id": "arn:aws:kms:ca-central-1:444455556666:key/x"}, "after": {"kms_key_id": None}}
        document = {"resource_changes": [{"address": "aws_cloudwatch_log_group.x", "mode": "managed", "type": "aws_cloudwatch_log_group", "change": change}]}
        self.assertEqual(run.encryption.plan_problems(document, run.encryption.load(ROOT)), [("aws_cloudwatch_log_group.x", "the encryption setting becomes weaker")])
        self.assertIn('"plan_encryption_weaker"', (ROOT / "scripts/local-workflow/run.py").read_text(encoding="utf-8"))
        self.assertTrue(json.dumps(document))


if __name__ == "__main__":
    unittest.main()
