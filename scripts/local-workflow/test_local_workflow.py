#!/usr/bin/env python3
"""Offline self-tests for the local workflow preflight and run wrapper.

Fake terraform and aws executables stand in for the real tools, so these tests
make no AWS call and need no credentials. A temporary Git repository supplies
the ignore and tracking checks.
"""
import base64
import json
import os
import subprocess
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import eks_tunnel  # noqa: E402
import empty_bucket  # noqa: E402
import handoff  # noqa: E402
import preflight  # noqa: E402
import run  # noqa: E402

FAKE_TERRAFORM = textwrap.dedent("""\
    #!/usr/bin/env python3
    import base64, json, os, sys
    with open(os.environ["FAKE_LOG"], "a") as log:
        log.write(json.dumps(["terraform"] + sys.argv[1:]) + "\\n")
    arguments = [a for a in sys.argv[1:] if not a.startswith("-chdir=")]
    if arguments[0] == "console":
        sys.stdin.read()
        values = open(os.environ["FAKE_VALUES"]).read().encode()
        print('"' + base64.b64encode(values).decode() + '"')
    elif arguments[0] == "plan":
        chdir = [a for a in sys.argv[1:] if a.startswith("-chdir=")][0].split("=", 1)[1]
        out = [a for a in arguments if a.startswith("-out=")][0].split("=", 1)[1]
        open(os.path.join(chdir, out), "w").write("fake plan")
    elif arguments[0] == "output":
        chdir = [a for a in sys.argv[1:] if a.startswith("-chdir=")][0].split("=", 1)[1]
        outputs = json.load(open(os.environ["FAKE_OUTPUTS"])).get(os.path.basename(chdir), {})
        if arguments[-1] not in outputs:
            sys.exit(1)
        print(json.dumps(outputs[arguments[-1]]))
    sys.exit(int(os.environ.get("FAKE_TF_EXIT_" + arguments[0].upper(), "0")))
    """)

FAKE_AWS = textwrap.dedent("""\
    #!/usr/bin/env python3
    import json, os, sys
    with open(os.environ["FAKE_LOG"], "a") as log:
        log.write(json.dumps(["aws"] + sys.argv[1:]) + "\\n")
    responses = json.load(open(os.environ["FAKE_AWS"]))
    key = " ".join(sys.argv[1:3])
    if sys.argv[1:3] == ["eks", "describe-addon-versions"]:
        key += " " + sys.argv[sys.argv.index("--addon-name") + 1]
    if key not in responses:
        sys.exit(254)
    print(json.dumps(responses[key]))
    """)

ACCOUNT = "444455556666"
NETWORK_REFERENCE = {
    "interface_version": 1, "routing_mode": "per_az", "vpc_id": "vpc-0a1b2c3d4e5f60718", "vpc_cidr": "10.40.0.0/16",
    "scope": {"environment": "dev", "partition": "aws", "region": "ca-central-1", "account_id": ACCOUNT},
    "private_subnet_ids": {"private1": "subnet-0a1b2c3d4e5f60711", "private2": "subnet-0a1b2c3d4e5f60712"},
    "public_subnet_ids": {"public1": "subnet-0a1b2c3d4e5f60713", "public2": "subnet-0a1b2c3d4e5f60714"},
    "subnet_azs": {"private": {"private1": "ca-central-1a", "private2": "ca-central-1b"}},
    "private_route_table_ids_by_subnet": {"private1": "rtb-0a1b2c3d4e5f60711", "private2": "rtb-0a1b2c3d4e5f60712"},
    "public_route_table_id": "rtb-0a1b2c3d4e5f60713", "nat_gateway_ids_by_az": {"ca-central-1a": "nat-0a1b2c3d4e5f60711"},
}
PLATFORM = {
    "project": "acme", "aws_account_id": ACCOUNT, "bootstrap_admin_role_arn": f"arn:aws:iam::{ACCOUNT}:role/eks-admin",
    "network_reference": NETWORK_REFERENCE, "kubernetes_version": "1.35",
    "addon_versions": {"vpc_cni": "v1.23.1-eksbuild.1", "coredns": "v1.14.3-eksbuild.16", "kube_proxy": "v1.35.3-eksbuild.25"},
    "node_group": {"ami_type": "AL2023_x86_64_STANDARD", "release_version": "1.35.9-20261112"},
    "node_https_egress_prefix_list_ids": ["pl-7da54014"],
}
AWS_OK = {
    "sts get-caller-identity": {"Account": ACCOUNT, "Arn": f"arn:aws:sts::{ACCOUNT}:assumed-role/operator/session", "UserId": "AROAEXAMPLE:session"},
    "eks describe-addon-versions vpc-cni": {"addons": [{"addonName": "vpc-cni", "addonVersions": [{"addonVersion": "v1.23.1-eksbuild.1", "compatibilities": [{"clusterVersion": "1.35"}]}]}]},
    "eks describe-addon-versions coredns": {"addons": [{"addonName": "coredns", "addonVersions": [{"addonVersion": "v1.14.3-eksbuild.16", "compatibilities": [{"clusterVersion": "1.35"}]}]}]},
    "eks describe-addon-versions kube-proxy": {"addons": [{"addonName": "kube-proxy", "addonVersions": [{"addonVersion": "v1.35.3-eksbuild.25", "compatibilities": [{"clusterVersion": "1.35"}]}]}]},
    "ssm get-parameter": {"Parameter": {"Value": "ami-0123abcd4567ef890"}},
    "s3api get-bucket-versioning": {"Status": "Enabled"},
    "ec2 describe-managed-prefix-lists": {"PrefixLists": [{"PrefixListId": "pl-7da54014", "PrefixListName": "com.amazonaws.ca-central-1.s3"}]},
    "s3api get-public-access-block": {"PublicAccessBlockConfiguration": {
        "BlockPublicAcls": True, "IgnorePublicAcls": True, "BlockPublicPolicy": True, "RestrictPublicBuckets": True}},
}
LOCAL_PLATFORM = textwrap.dedent(f"""\
    project                  = "acme"
    aws_account_id           = "{ACCOUNT}"
    bootstrap_admin_role_arn = "arn:aws:iam::{ACCOUNT}:role/eks-admin"
    network_reference        = {{}}
    """)


class Workspace:
    """A temporary Git repository with one fake root and fake tool executables."""

    def __init__(self, root_name="platform", values=PLATFORM, local=LOCAL_PLATFORM, aws=AWS_OK):
        self.temporary = tempfile.TemporaryDirectory()
        base = Path(self.temporary.name)
        self.services = base / "repo/infra/services/dev/ca-central-1"
        self.root = self.services / root_name
        self.root.mkdir(parents=True)
        (base / "repo/.gitignore").write_text("*.tfvars\n*.tfplan\n!terraform.tfvars\n*_override.tf\n*.tfbackend\n")
        (self.root / "variables.tf").write_text("".join(f'variable "{name}" {{}}\n' for name in values))
        subprocess.run(["git", "init", "-q", str(base / "repo")], check=True)
        if local is not None:
            (self.root / "local.auto.tfvars").write_text(local)
        self.log = base / "calls.jsonl"
        self.log.touch()
        (base / "values.json").write_text(json.dumps(values))
        (base / "aws.json").write_text(json.dumps(aws))
        self.terraform = self.tool(base / "terraform", FAKE_TERRAFORM)
        self.aws = self.tool(base / "aws", FAKE_AWS)
        self.env = {"PATH": os.environ["PATH"], "FAKE_LOG": str(self.log), "FAKE_VALUES": str(base / "values.json"),
                    "FAKE_AWS": str(base / "aws.json")}

    @staticmethod
    def tool(path, source):
        path.write_text(source)
        path.chmod(0o755)
        return str(path)

    def use_backend(self, project="acme", root_name="platform", override=None, config=None):
        """Install the repository's backend example files with the project filled in."""
        example = preflight.SERVICES / "network"
        (self.root / preflight.BACKEND_OVERRIDE).write_text(
            override if override is not None else (example / "backend_override.tf.example").read_text())
        text = (example / "backend.s3.tfbackend.example").read_text()
        text = text.replace('"project-dev-s3-tfstate"', f'"{project}-dev-s3-tfstate"').replace(
            '"project/dev/ca-central-1/network/', f'"{project}/dev/ca-central-1/{root_name}/')
        (self.root / preflight.BACKEND_CONFIG).write_text(config if config is not None else text)

    def calls(self):
        return [json.loads(line) for line in self.log.read_text().splitlines()]

    def close(self):
        self.temporary.cleanup()


class PreflightTests(unittest.TestCase):
    def check(self, workspace, root_name="platform", live=False, env=None):
        return preflight.preflight(root_name, workspace.terraform, workspace.aws, live=live,
                                   services=workspace.services, env=env or workspace.env)

    def test_effective_values_round_trip(self):
        workspace = Workspace()
        self.addCleanup(workspace.close)
        self.assertEqual(preflight.effective_values(workspace.root, workspace.terraform, workspace.env), PLATFORM)

    def test_offline_console_refuses_initialized_backend_before_any_process(self):
        from unittest.mock import patch
        workspace = Workspace()
        self.addCleanup(workspace.close)
        backend = workspace.root / ".terraform/terraform.tfstate"
        backend.parent.mkdir()
        backend.write_bytes(b"local test sentinel")
        with patch.object(preflight.subprocess, "run", side_effect=AssertionError("process started")):
            with self.assertRaisesRegex(preflight.PreflightError, "offline_console_initialized_backend"):
                preflight.effective_values(workspace.root, "/should-not-run", workspace.env)
            with self.assertRaisesRegex(preflight.PreflightError, "stateful_console_refused"):
                preflight.effective_values(workspace.root, "/should-not-run", workspace.env | {"CI": "true"},
                                           workstation=True)
        self.assertEqual(backend.read_bytes(), b"local test sentinel")

    def test_ready_root_passes_offline_and_live(self):
        workspace = Workspace()
        self.addCleanup(workspace.close)
        self.assertEqual(self.check(workspace)["findings"], [])
        report = self.check(workspace, live=True)
        self.assertEqual((report["status"], report["findings"]), ("passed", []))
        aws_calls = [call[1:3] for call in workspace.calls() if call[0] == "aws"]
        self.assertTrue(aws_calls and all(tuple(call) in preflight.READ_ONLY_AWS for call in aws_calls))
        parameter = [call for call in workspace.calls() if call[1:3] == ["ssm", "get-parameter"]][0]
        self.assertIn("/aws/service/eks/optimized-ami/1.35/amazon-linux-2023/x86_64/standard/"
                      "amazon-eks-node-al2023-x86_64-standard-1.35-v20261112/image_id", parameter)

    def test_missing_local_file_is_refused(self):
        workspace = Workspace(local=None)
        self.addCleanup(workspace.close)
        self.assertIn("local_tfvars_missing", self.check(workspace)["findings"])

    def test_tracked_local_file_is_refused(self):
        workspace = Workspace()
        self.addCleanup(workspace.close)
        subprocess.run(["git", "-C", str(workspace.root), "add", "-f", "local.auto.tfvars"], check=True)
        self.assertIn("local_tfvars_tracked", self.check(workspace)["findings"])

    def test_unignored_local_file_is_refused(self):
        workspace = Workspace()
        self.addCleanup(workspace.close)
        (workspace.services.parents[3] / ".gitignore").write_text("")
        self.assertIn("local_tfvars_not_ignored", self.check(workspace)["findings"])

    def test_every_environment_input_must_be_set_locally(self):
        workspace = Workspace(local='project = "acme"\n')
        self.addCleanup(workspace.close)
        findings = self.check(workspace)["findings"]
        for key in ("aws_account_id", "bootstrap_admin_role_arn", "network_reference"):
            self.assertIn("local_value_missing:" + key, findings)

    def test_committed_placeholders_are_refused(self):
        committed = dict(PLATFORM, project="project", aws_account_id="123456789012",
                         bootstrap_admin_role_arn="arn:aws:iam::123456789012:role/example-role",
                         network_reference=dict(NETWORK_REFERENCE, vpc_id="vpc-0123456789abcdef0",
                                                scope=dict(NETWORK_REFERENCE["scope"], account_id="123456789012")))
        workspace = Workspace(values=committed)
        self.addCleanup(workspace.close)
        self.assertEqual(sorted(self.check(workspace)["findings"]), sorted(
            ["placeholder:project", "placeholder:aws_account_id", "placeholder:bootstrap_admin_role_arn",
             "placeholder:network_reference"]))

    def test_unedited_example_values_are_refused(self):
        example = dict(PLATFORM, project="myproj", aws_account_id="111122223333",
                       bootstrap_admin_role_arn="arn:aws:iam::111122223333:role/your-eks-admin-role",
                       network_reference=dict(NETWORK_REFERENCE, vpc_id="vpc-..."))
        workspace = Workspace(values=example)
        self.addCleanup(workspace.close)
        findings = self.check(workspace)["findings"]
        self.assertTrue({"placeholder:project", "placeholder:aws_account_id", "placeholder:bootstrap_admin_role_arn",
                         "placeholder:network_reference"} <= set(findings))

    def test_placeholder_patterns_per_root(self):
        cases = {
            "api": {"callback_urls": ["https://app.example.com/callback"], "logout_urls": ["https://app.your-domain.test/logout"],
                    "default_redirect_uri": "https://app.example.org/callback"},
            "serverless-api": {"artifact_object_version": "placeholder-object-version"},
        }
        for root_name, values in cases.items():
            findings = preflight.value_findings(root_name, dict(values, project="acme", aws_account_id=ACCOUNT))
            self.assertEqual(sorted(findings), sorted("placeholder:" + key for key in values), root_name)
        clean = {"project": "acme", "aws_account_id": ACCOUNT, "callback_urls": ["https://app.acme.dev/callback"],
                 "logout_urls": ["https://app.acme.dev/logout"], "default_redirect_uri": "https://app.acme.dev/callback"}
        self.assertEqual(preflight.value_findings("api", clean), [])
        self.assertEqual(preflight.value_findings("serverless-api", {"project": "acme", "aws_account_id": ACCOUNT,
                         "artifact_object_version": "3HL4kqtJlcpXroDTDmJ.rmSp123456789012"}), [])

    def test_other_account_in_reference_is_refused(self):
        foreign = dict(PLATFORM, bootstrap_admin_role_arn="arn:aws:iam::999988887777:role/eks-admin")
        self.assertEqual(preflight.value_findings("platform", foreign), ["account_mismatch:bootstrap_admin_role_arn"])

    def test_live_refusals(self):
        workspace = Workspace()
        self.addCleanup(workspace.close)
        self.assertEqual(self.check(workspace, live=True, env=dict(workspace.env, GITHUB_ACTIONS="true"))["findings"], ["live_refused_in_ci"])
        self.assertEqual(self.check(workspace, live=True, env=dict(workspace.env, CI="true"))["findings"], ["live_refused_in_ci"])
        self.assertEqual(self.check(workspace, live=True, env=dict(workspace.env, AWS_ENDPOINT_URL_STS="https://localhost:4566"))["findings"],
                         ["live_refused_endpoint_override"])
        self.assertFalse([call for call in workspace.calls() if call[0] == "aws"])

    def test_live_account_and_catalog_failures(self):
        scenarios = [
            (dict(AWS_OK, **{"sts get-caller-identity": {"Account": "999988887777"}}), ["caller_account_mismatch"]),
            (dict(AWS_OK, **{"sts get-caller-identity": {"Account": "000000000000"}}), ["caller_account_synthetic"]),
            ({k: v for k, v in AWS_OK.items() if k != "sts get-caller-identity"}, ["caller_identity_unavailable"]),
            (dict(AWS_OK, **{"eks describe-addon-versions coredns": {"addons": [{"addonName": "coredns", "addonVersions": [
                {"addonVersion": "v1.14.3-eksbuild.16", "compatibilities": [{"clusterVersion": "1.36"}]}]}]}}), ["addon_version_unavailable:coredns"]),
            ({k: v for k, v in AWS_OK.items() if k != "ssm get-parameter"}, ["node_release_unavailable"]),
            (dict(AWS_OK, **{"ec2 describe-managed-prefix-lists": {"PrefixLists": [{"PrefixListId": "pl-0123abcd"}]}}), ["s3_prefix_list_mismatch"]),
            ({k: v for k, v in AWS_OK.items() if k != "ec2 describe-managed-prefix-lists"}, ["s3_prefix_list_mismatch"]),
        ]
        for responses, expected in scenarios:
            workspace = Workspace(aws=responses)
            self.addCleanup(workspace.close)
            self.assertEqual(self.check(workspace, live=True)["findings"], expected)

    def test_live_is_skipped_after_offline_findings(self):
        workspace = Workspace(local=None)
        self.addCleanup(workspace.close)
        self.assertIn("live_skipped_offline_findings", self.check(workspace, live=True)["findings"])
        self.assertFalse([call for call in workspace.calls() if call[0] == "aws"])

    def test_only_read_only_aws_commands_are_allowed(self):
        with self.assertRaises(preflight.PreflightError):
            preflight.run_aws("aws", ["eks", "delete-cluster", "--name", "x"], {})

    def test_console_failure_stops(self):
        workspace = Workspace()
        self.addCleanup(workspace.close)
        with self.assertRaises(preflight.PreflightError):
            self.check(workspace, env=dict(workspace.env, FAKE_TF_EXIT_CONSOLE="1", FAKE_VALUES="/nonexistent"))


class BackendTests(unittest.TestCase):
    def check(self, workspace, live=False, env=None):
        return preflight.preflight("platform", workspace.terraform, workspace.aws, live=live,
                                   services=workspace.services, env=env or workspace.env)["findings"]

    def test_repository_examples_pass_once_filled_in(self):
        workspace = Workspace()
        self.addCleanup(workspace.close)
        workspace.use_backend()
        self.assertEqual(self.check(workspace), [])
        self.assertEqual(self.check(workspace, live=True), [])
        buckets = [call for call in workspace.calls() if call[1:2] == ["s3api"]]
        self.assertEqual({tuple(call[1:3]) for call in buckets}, {("s3api", "get-bucket-versioning"), ("s3api", "get-public-access-block")})
        self.assertTrue(all("acme-dev-s3-tfstate" in call for call in buckets))

    def test_unedited_examples_are_refused(self):
        workspace = Workspace()
        self.addCleanup(workspace.close)
        workspace.use_backend(project="project")
        self.assertEqual(self.check(workspace), ["backend_bucket_mismatch", "backend_key_mismatch"])
        placeholder = Workspace(values=dict(PLATFORM, project="project"))
        self.addCleanup(placeholder.close)
        placeholder.use_backend(project="project")
        self.assertEqual(self.check(placeholder), ["placeholder:project", "placeholder:backend"])

    def test_backend_setting_findings(self):
        good = 'bucket = "acme-dev-s3-tfstate"\nkey = "acme/dev/ca-central-1/platform/terraform.tfstate"\nregion = "ca-central-1"\nuse_lockfile = true\nencrypt = true\n'
        cases = {
            good.replace("platform/", "network/"): ["backend_key_mismatch"],
            good.replace('"acme-dev-s3-tfstate"', '"other-dev-s3-tfstate"'): ["backend_bucket_mismatch"],
            good.replace('region = "ca-central-1"', 'region = "us-east-1"'): ["backend_region_mismatch"],
            good.replace("use_lockfile = true", "use_lockfile = false"): ["backend_lockfile_disabled"],
            good.replace("encrypt = true", "encrypt = false"): ["backend_encryption_disabled"],
            good + 'profile = "admin"\n': ["backend_config_settings"],
            good.replace("use_lockfile = true\n", ""): ["backend_config_settings"],
            good + "role_arn = arn\n": ["backend_config_unparsable"],
            good + 'bucket = "acme-dev-s3-tfstate"\n': ["backend_config_unparsable"],
        }
        for config, expected in cases.items():
            workspace = Workspace()
            self.addCleanup(workspace.close)
            workspace.use_backend(config=config)
            self.assertEqual(self.check(workspace), expected, config)

    def test_override_must_stay_empty(self):
        workspace = Workspace()
        self.addCleanup(workspace.close)
        workspace.use_backend(override='terraform {\n  backend "s3" {\n    bucket = "x"\n  }\n}\n')
        self.assertEqual(self.check(workspace), ["backend_override_unexpected_content"])

    def test_incomplete_backend_files(self):
        workspace = Workspace()
        self.addCleanup(workspace.close)
        workspace.use_backend()
        (workspace.root / preflight.BACKEND_CONFIG).unlink()
        self.assertEqual(self.check(workspace), ["backend_config_missing"])
        workspace.use_backend()
        (workspace.root / preflight.BACKEND_OVERRIDE).unlink()
        self.assertEqual(self.check(workspace), ["backend_config_without_override"])

    def test_tracked_backend_files_are_refused(self):
        workspace = Workspace()
        self.addCleanup(workspace.close)
        workspace.use_backend()
        subprocess.run(["git", "-C", str(workspace.root), "add", "-f", preflight.BACKEND_CONFIG, preflight.BACKEND_OVERRIDE], check=True)
        self.assertEqual(sorted(self.check(workspace)), ["backend_config_tracked", "backend_override_tracked"])

    def test_bootstrap_root_stays_local(self):
        values = {"project": "acme", "aws_account_id": ACCOUNT, "tags": {}}
        workspace = Workspace(root_name="tfstate", values=values, local=f'project = "acme"\naws_account_id = "{ACCOUNT}"\n')
        self.addCleanup(workspace.close)
        self.assertEqual(preflight.preflight("tfstate", workspace.terraform, services=workspace.services, env=workspace.env)["findings"], [])
        workspace.use_backend(root_name="tfstate")
        self.assertEqual(preflight.preflight("tfstate", workspace.terraform, services=workspace.services, env=workspace.env)["findings"],
                         ["bootstrap_backend_must_stay_local"])

    def test_live_state_bucket_findings(self):
        scenarios = [
            (dict(AWS_OK, **{"s3api get-bucket-versioning": {"Status": "Suspended"}}), ["state_bucket_versioning_not_enabled"]),
            (dict(AWS_OK, **{"s3api get-bucket-versioning": {}}), ["state_bucket_versioning_not_enabled"]),
            ({k: v for k, v in AWS_OK.items() if k != "s3api get-bucket-versioning"}, ["state_bucket_unavailable"]),
            (dict(AWS_OK, **{"s3api get-public-access-block": {"PublicAccessBlockConfiguration": {
                "BlockPublicAcls": True, "IgnorePublicAcls": True, "BlockPublicPolicy": False, "RestrictPublicBuckets": True}}}),
             ["state_bucket_public_access_not_blocked"]),
        ]
        for responses, expected in scenarios:
            workspace = Workspace(aws=responses)
            self.addCleanup(workspace.close)
            workspace.use_backend()
            self.assertEqual(self.check(workspace, live=True), expected)

    def test_local_value_reads_plain_strings_only(self):
        workspace = Workspace(local='project = "acme" # mine\naws_account_id = var.x\n')
        self.addCleanup(workspace.close)
        self.assertEqual(preflight.local_value(workspace.root, "project"), "acme")
        self.assertIsNone(preflight.local_value(workspace.root, "aws_account_id"))


class AutomationRefusalTests(unittest.TestCase):
    def test_refusal_codes(self):
        self.assertEqual(preflight.automation_refusal({}), None)
        self.assertEqual(preflight.automation_refusal({"GITHUB_ACTIONS": "true"}), "live_refused_in_ci")
        self.assertEqual(preflight.automation_refusal({"CLAUDE_CODE_REMOTE": "true"}), "live_refused_in_cloud_session")
        self.assertEqual(preflight.automation_refusal({"CODEX_SANDBOX": "seatbelt"}), "live_refused_in_cloud_session")
        for variable in preflight.CREDENTIAL_VARIABLES:
            self.assertEqual(preflight.automation_refusal({variable: "proxy-injected"}), "live_refused_placeholder_credentials")
        self.assertEqual(preflight.automation_refusal({"AWS_ENDPOINT_URL": "https://localhost"}), "live_refused_endpoint_override")

    def test_live_preflight_refused_in_cloud_session_without_aws_calls(self):
        for extra in ({"CLAUDE_CODE_REMOTE": "true"}, {"AWS_ACCESS_KEY_ID": "proxy-injected", "AWS_SECRET_ACCESS_KEY": "proxy-injected"}):
            workspace = Workspace()
            self.addCleanup(workspace.close)
            report = preflight.preflight("platform", workspace.terraform, workspace.aws, live=True, services=workspace.services,
                                         env=dict(workspace.env, **extra))
            self.assertEqual(len(report["findings"]), 1)
            self.assertTrue(report["findings"][0].startswith("live_refused_"))
            self.assertFalse([call for call in workspace.calls() if call[0] == "aws"])


class RunTests(unittest.TestCase):
    def operate(self, workspace, command, answer="platform", env=None):
        messages = []
        code = run.run("platform", command, workspace.terraform, workspace.aws, services=workspace.services,
                       env=env or workspace.env, confirm=lambda _prompt: answer, out=messages.append)
        terraform = [[a for a in call[1:] if not a.startswith("-chdir=")] for call in workspace.calls() if call[0] == "terraform"]
        return code, [call[0] for call in terraform], terraform, messages

    def test_apply_runs_exact_saved_plan_after_confirmation(self):
        workspace = Workspace()
        self.addCleanup(workspace.close)
        code, steps, calls, _ = self.operate(workspace, "apply")
        self.assertEqual((code, steps), (0, ["init", "console", "plan", "apply"]))
        self.assertIn("-lockfile=readonly", calls[0])
        self.assertEqual(calls[3], ["apply", "-input=false", run.PLAN_FILE])
        self.assertFalse((workspace.root / run.PLAN_FILE).exists())

    def test_destroy_plans_destroy(self):
        workspace = Workspace()
        self.addCleanup(workspace.close)
        code, steps, calls, _ = self.operate(workspace, "destroy")
        self.assertEqual((code, steps), (0, ["init", "console", "plan", "apply"]))
        self.assertIn("-destroy", calls[2])

    def test_plan_never_applies(self):
        workspace = Workspace()
        self.addCleanup(workspace.close)
        code, steps, _, _ = self.operate(workspace, "plan")
        self.assertEqual((code, steps), (0, ["init", "console", "plan"]))
        self.assertFalse((workspace.root / run.PLAN_FILE).exists())

    def test_wrong_confirmation_changes_nothing(self):
        workspace = Workspace()
        self.addCleanup(workspace.close)
        code, steps, _, messages = self.operate(workspace, "apply", answer="yes")
        self.assertEqual((code, steps), (1, ["init", "console", "plan"]))
        self.assertIn("Not confirmed; nothing was changed.", messages)
        self.assertFalse((workspace.root / run.PLAN_FILE).exists())

    def test_failed_preflight_stops_before_plan(self):
        workspace = Workspace(local=None)
        self.addCleanup(workspace.close)
        code, steps, _, _ = self.operate(workspace, "apply")
        self.assertEqual((code, steps), (1, ["init", "console"]))

    def test_ci_is_refused_before_any_tool(self):
        workspace = Workspace()
        self.addCleanup(workspace.close)
        code, steps, _, _ = self.operate(workspace, "apply", env=dict(workspace.env, GITHUB_ACTIONS="true"))
        self.assertEqual((code, steps), (1, []))
        self.assertEqual(workspace.calls(), [])

    def test_cloud_session_is_refused_before_any_tool(self):
        for extra in ({"CLAUDE_CODE_REMOTE": "true"}, {"AWS_ACCESS_KEY_ID": "proxy-injected"}):
            workspace = Workspace()
            self.addCleanup(workspace.close)
            code, steps, _, messages = self.operate(workspace, "apply", env=dict(workspace.env, **extra))
            self.assertEqual((code, steps, workspace.calls()), (1, [], []))
            self.assertTrue(messages[0].startswith("Refused (live_refused_"))

    def test_every_root_is_refused_in_ci_and_cloud_before_any_tool(self):
        self.assertIn("registry", preflight.ENVIRONMENT_INPUTS)
        for root_name in sorted(preflight.ENVIRONMENT_INPUTS):
            for extra, code_name in (({"GITHUB_ACTIONS": "true"}, "live_refused_in_ci"),
                                     ({"CLAUDE_CODE_REMOTE": "true"}, "live_refused_in_cloud_session")):
                workspace = Workspace(root_name=root_name)
                self.addCleanup(workspace.close)
                messages = []
                code = run.run(root_name, "apply", workspace.terraform, workspace.aws, services=workspace.services,
                               env=dict(workspace.env, **extra), confirm=lambda _prompt, name=root_name: name,
                               out=messages.append)
                self.assertEqual((root_name, code, workspace.calls()), (root_name, 1, []))
                self.assertTrue(messages[0].startswith("Refused (" + code_name + ")"))

    def test_s3_backend_init_passes_backend_settings(self):
        workspace = Workspace()
        self.addCleanup(workspace.close)
        workspace.use_backend()
        code, steps, calls, _ = self.operate(workspace, "plan")
        self.assertEqual((code, steps), (0, ["init", "console", "plan"]))
        self.assertIn("-backend-config=" + preflight.BACKEND_CONFIG, calls[0])

    def test_migrate_state_checks_before_moving_state(self):
        workspace = Workspace()
        self.addCleanup(workspace.close)
        workspace.use_backend()
        actual, inputs = subprocess.run, []
        def capture(argv, *args, **kwargs):
            if argv[0] == workspace.terraform:
                inputs.append((next(a for a in argv[1:] if not a.startswith("-chdir=")), kwargs["env"]["TF_INPUT"]))
            return actual(argv, *args, **kwargs)
        with guard_patch.object(subprocess, "run", side_effect=capture):
            code, steps, calls, messages = self.operate(workspace, "migrate-state")
        # Only the copy itself may ask a question; the following readback may not.
        self.assertEqual(inputs, [("init", "true"), ("console", "false")])
        self.assertEqual((code, steps), (0, ["init", "console"]))
        self.assertEqual(calls[0], ["init", "-lockfile=readonly", "-backend-config=" + preflight.BACKEND_CONFIG, "-migrate-state"])
        order = [call[1] if call[0] == "aws" else "terraform" for call in workspace.calls()]
        self.assertEqual(order[:4], ["sts", "s3api", "s3api", "terraform"])
        self.assertTrue(messages[-1].startswith("Migrated; preflight passed"))

    def test_migrate_state_refusals_change_nothing(self):
        scenarios = [
            ("no_override", None, AWS_OK, "Refused: copy backend_override.tf.example"),
            ("versioning_off", "acme", dict(AWS_OK, **{"s3api get-bucket-versioning": {"Status": "Suspended"}}), "state_bucket_versioning_not_enabled"),
            ("wrong_account", "acme", dict(AWS_OK, **{"sts get-caller-identity": {"Account": "999988887777"}}), "caller_account_mismatch"),
            ("placeholder_project", "project", AWS_OK, "placeholder:backend"),
        ]
        for name, project, responses, message in scenarios:
            local = LOCAL_PLATFORM.replace('"acme"', f'"{project}"') if project else LOCAL_PLATFORM
            workspace = Workspace(local=local, aws=responses)
            self.addCleanup(workspace.close)
            if project:
                workspace.use_backend(project=project)
            code, steps, _, messages = self.operate(workspace, "migrate-state")
            self.assertEqual((code, steps), (1, []), name)
            self.assertIn(message, messages[-1], name)

    def test_unignored_plan_path_is_refused(self):
        workspace = Workspace()
        self.addCleanup(workspace.close)
        (workspace.services.parents[3] / ".gitignore").write_text("*.tfvars\n")
        code, steps, _, _ = self.operate(workspace, "plan")
        self.assertEqual((code, steps), (1, []))

    def test_failed_plan_removes_partial_plan_and_stops(self):
        workspace = Workspace()
        self.addCleanup(workspace.close)
        with self.assertRaises(preflight.PreflightError):
            self.operate(workspace, "apply", env=dict(workspace.env, FAKE_TF_EXIT_PLAN="1"))
        self.assertFalse((workspace.root / run.PLAN_FILE).exists())
        self.assertNotIn("apply", [call[1] for call in workspace.calls() if call[0] == "terraform" and len(call) > 1
                                   and not call[1].startswith("-chdir=")])


PLATFORM_OUTPUT = {"cluster_name": "acme-dev-eks", "endpoint": "https://ABCDEF0123.gr7.ca-central-1.eks.amazonaws.com",
                   "certificate_authority_data": "Q0EtREFUQQ=="}


class Services:
    """A temporary Git repository with several roots and fake tools for the hand-off scripts."""

    def __init__(self, outputs, locals_by_root, aws=AWS_OK):
        self.temporary = tempfile.TemporaryDirectory()
        base = Path(self.temporary.name)
        self.repo = base / "repo"
        self.services = self.repo / "infra/services/dev/ca-central-1"
        for name in ("network", "platform", "developer-access", "serverless-api"):
            (self.services / name).mkdir(parents=True)
        (self.repo / ".gitignore").write_text("*.tfvars\n*.tfplan\n!terraform.tfvars\n*_override.tf\n*.tfbackend\n")
        subprocess.run(["git", "init", "-q", str(self.repo)], check=True)
        for name, text in locals_by_root.items():
            (self.services / name / "local.auto.tfvars").write_text(text)
        self.log = base / "calls.jsonl"
        self.log.touch()
        (base / "outputs.json").write_text(json.dumps(outputs))
        (base / "aws.json").write_text(json.dumps(aws))
        self.terraform = Workspace.tool(base / "terraform", FAKE_TERRAFORM)
        self.aws = Workspace.tool(base / "aws", FAKE_AWS)
        self.home = base / "home"
        self.env = {"PATH": os.environ["PATH"], "FAKE_LOG": str(self.log), "FAKE_OUTPUTS": str(base / "outputs.json"),
                    "FAKE_AWS": str(base / "aws.json")}

    def calls(self):
        return [json.loads(line) for line in self.log.read_text().splitlines()]

    def close(self):
        self.temporary.cleanup()


class HandoffTests(unittest.TestCase):
    LOCAL = f'project = "acme"\naws_account_id = "{ACCOUNT}"\nnetwork_reference = {{\n  vpc_id = "vpc-..."\n  nested = {{ a = "}}" }}\n}}\ninstance_type = "t3.micro"\n'

    def test_network_output_replaces_reference_in_both_roots(self):
        services = Services({"network": {"network": NETWORK_REFERENCE}}, {"platform": self.LOCAL, "developer-access": self.LOCAL})
        self.addCleanup(services.close)
        messages = []
        self.assertEqual(handoff.handoff_network(services.terraform, services.services, services.env, messages.append), 0)
        for name in ("platform", "developer-access"):
            text = (services.services / name / "local.auto.tfvars").read_text()
            self.assertIn('"vpc_id": "vpc-0a1b2c3d4e5f60718"', text)
            self.assertNotIn("vpc-...", text)
            self.assertTrue(text.startswith('project = "acme"') and text.rstrip().endswith('instance_type = "t3.micro"'))
            self.assertEqual(text.count("network_reference ="), 1)

    def test_reference_is_appended_when_absent(self):
        local = f'project = "acme"\naws_account_id = "{ACCOUNT}"\n'
        services = Services({"network": {"network": NETWORK_REFERENCE}}, {"platform": local, "developer-access": local})
        self.addCleanup(services.close)
        self.assertEqual(handoff.handoff_network(services.terraform, services.services, services.env, lambda _m: None), 0)
        self.assertIn("network_reference = {", (services.services / "platform/local.auto.tfvars").read_text())

    def test_handoff_parser_preserves_legacy_bytes_and_refuses_partial_writes(self):
        from unittest.mock import patch
        target = "network_reference"
        data = (
            '# network_reference = fake\r\n'
            'other = <<-EXAMPLE\r\n  network_reference = fake\r\n  EXAMPLE\r\n'
            '  network_reference = { /* } */ vpc_id = "vpc-old" } // keep }\r\n'
            'remaining = "unchanged"'
        )
        with tempfile.TemporaryDirectory() as scratch:
            path = Path(scratch) / "local.auto.tfvars"
            path.write_bytes(data.encode())
            handoff.write_assignment(path, target, {"vpc_id": "vpc-new"})
            current = path.read_bytes()
            self.assertIn(b'  network_reference = {\r\n  "vpc_id": "vpc-new"\r\n} // keep }\r\n', current)
            self.assertTrue(current.endswith(b'remaining = "unchanged"'))
            self.assertEqual(handoff.assignment_span("  network_reference = null", target), (2, 26))
            for value, expected in (
                ("network_reference = {}\nnetwork_reference = null", "duplicate_assignment"),
                ("network_reference = { x = [} ]", "unbalanced_assignment"),
                ("network_reference = /* partial", "malformed_handoff_token"),
                ("network_reference = null + call()", "trailing_assignment_value"),
                ("network_reference =", "missing_assignment_value"),
            ):
                with self.subTest(value=value), self.assertRaisesRegex(preflight.PreflightError, expected):
                    handoff.assignment_span(value, target)
            with patch.object(handoff.os, "replace", side_effect=OSError("fixture")):
                with self.assertRaises(OSError):
                    handoff.write_assignment(path, target, {"vpc_id": "vpc-other"})
            self.assertEqual(path.read_bytes(), current)
            self.assertEqual(list(path.parent.iterdir()), [path])

    def test_other_account_and_missing_files_are_refused(self):
        other = self.LOCAL.replace(ACCOUNT, "999988887777")
        for locals_by_root in ({"platform": other, "developer-access": self.LOCAL}, {"platform": self.LOCAL}):
            services = Services({"network": {"network": NETWORK_REFERENCE}}, locals_by_root)
            self.addCleanup(services.close)
            before = {n: (services.services / n / "local.auto.tfvars").read_text() for n in locals_by_root}
            self.assertEqual(handoff.handoff_network(services.terraform, services.services, services.env, lambda _m: None), 1)
            self.assertEqual(before["platform"], (services.services / "platform/local.auto.tfvars").read_text())

    def test_unapplied_network_stops(self):
        services = Services({}, {"platform": self.LOCAL, "developer-access": self.LOCAL})
        self.addCleanup(services.close)
        with self.assertRaises(preflight.PreflightError):
            handoff.handoff_network(services.terraform, services.services, services.env, lambda _m: None)

    def test_refused_in_cloud_session(self):
        services = Services({"network": {"network": NETWORK_REFERENCE}}, {"platform": self.LOCAL, "developer-access": self.LOCAL})
        self.addCleanup(services.close)
        self.assertEqual(handoff.handoff_network(services.terraform, services.services, dict(services.env, CLAUDE_CODE_REMOTE="true"), lambda _m: None), 1)
        self.assertEqual(services.calls(), [])


class TunnelTests(unittest.TestCase):
    OUTPUTS = {"platform": {"platform": PLATFORM_OUTPUT}, "developer-access": {"developer_access": {"instance_id": "i-0123456789abcdef0", "region": "ca-central-1"}}}

    def test_kubeconfig_keeps_tls_verification_and_stores_no_token(self):
        services = Services(self.OUTPUTS, {})
        self.addCleanup(services.close)
        path = services.home / "kube.json"
        self.assertEqual(eks_tunnel.write_kubeconfig(services.terraform, str(path), 9443, "arn:aws:iam::444455556666:role/eks-admin",
                                                     services.services, services.env, lambda _m: None), 0)
        config = json.loads(path.read_text())
        cluster = config["clusters"][0]["cluster"]
        self.assertEqual(cluster["server"], "https://127.0.0.1:9443")
        self.assertEqual(cluster["tls-server-name"], "ABCDEF0123.gr7.ca-central-1.eks.amazonaws.com".lower())
        self.assertNotIn("insecure-skip-tls-verify", json.dumps(config))
        exec_args = config["users"][0]["user"]["exec"]["args"]
        self.assertEqual(exec_args[:4], ["eks", "get-token", "--cluster-name", "acme-dev-eks"])
        self.assertIn("--role-arn", exec_args)
        self.assertNotIn("token", json.dumps(config["users"][0]["user"]).replace("get-token", ""))
        self.assertEqual(path.stat().st_mode & 0o777, 0o600)

    def test_kubeconfig_refuses_repository_path_and_bad_endpoint(self):
        services = Services(self.OUTPUTS, {})
        self.addCleanup(services.close)
        inside = preflight.REPOSITORY / "kubeconfig.json"
        self.assertEqual(eks_tunnel.write_kubeconfig(services.terraform, str(inside), 8443, None, services.services, services.env, lambda _m: None), 1)
        self.assertFalse(inside.exists())
        with self.assertRaises(preflight.PreflightError):
            eks_tunnel.endpoint_host({"endpoint": "https://evil.example.com"})

    def test_start_forwards_to_the_endpoint_through_the_host(self):
        services = Services(self.OUTPUTS, {})
        self.addCleanup(services.close)
        self.assertEqual(eks_tunnel.start_tunnel(services.terraform, services.aws, 8443, services.services, services.env, lambda _m: None), 254)
        call = [c for c in services.calls() if c[0] == "aws"][0]
        self.assertEqual(call[1:3], ["ssm", "start-session"])
        self.assertIn("AWS-StartPortForwardingSessionToRemoteHost", call)
        self.assertIn("host=abcdef0123.gr7.ca-central-1.eks.amazonaws.com,portNumber=443,localPortNumber=8443", call)
        self.assertIn("i-0123456789abcdef0", call)

    def test_tunnel_refused_in_ci(self):
        services = Services(self.OUTPUTS, {})
        self.addCleanup(services.close)
        self.assertEqual(eks_tunnel.start_tunnel(services.terraform, services.aws, 8443, services.services, dict(services.env, GITHUB_ACTIONS="true"), lambda _m: None), 1)
        self.assertEqual(services.calls(), [])


class PublishArtifactTests(unittest.TestCase):
    VALUES = {"project": "acme", "aws_account_id": ACCOUNT, "artifact_key": "lambda/function.zip", "artifact_object_version": "placeholder-object-version"}
    LOCAL = f'project = "acme"\naws_account_id = "{ACCOUNT}"\nartifact_object_version = "your-uploaded-object-version-id"\n'

    def workspace(self, aws=None):
        responses = dict(AWS_OK, **{"s3api put-object": {"VersionId": "3HL4kqtJlcpXroDTDmJ.rmSpXd3dIbrHY"}}) if aws is None else aws
        workspace = Workspace(root_name="serverless-api", values=self.VALUES, local=self.LOCAL, aws=responses)
        self.addCleanup(workspace.close)
        (workspace.root / "function").mkdir()
        (workspace.root / "function/function.zip").write_bytes(b"PK")
        return workspace

    def publish(self, workspace, answer="serverless-api", env=None):
        messages = []
        code = run.run("serverless-api", "publish-artifact", workspace.terraform, workspace.aws, services=workspace.services,
                       env=env or workspace.env, confirm=lambda _p: answer, out=messages.append)
        return code, messages

    def test_creates_bucket_uploads_and_records_version(self):
        workspace = self.workspace()
        code, _ = self.publish(workspace, env=dict(workspace.env, FAKE_TF_EXIT_PLAN="2"))
        self.assertEqual(code, 0)
        steps = [c[2] if c[1].startswith("-chdir=") else c[1] for c in workspace.calls() if c[0] == "terraform"]
        self.assertEqual(steps, ["init", "console", "console", "plan", "apply"])
        plan = [c for c in workspace.calls() if c[0] == "terraform" and "plan" in c][0]
        self.assertEqual([a for a in plan if a.startswith("-target=")], ["-target=module.serverless_api.module.artifact_bucket"])
        # The target is the address in the committed root and stack, not only a name in this script.
        root = preflight.SERVICES / "serverless-api"
        self.assertIn('module "serverless_api" {', (root / "main.tf").read_text())
        self.assertIn("to = module.serverless_api.module.artifact_bucket", " ".join((root / "moved.tf").read_text().split()))
        self.assertIn('module "artifact_bucket" {', (preflight.REPOSITORY / "infra/stacks/serverless-api/main.tf").read_text())
        upload = [c for c in workspace.calls() if c[1:3] == ["s3api", "put-object"]][0]
        self.assertEqual(upload[upload.index("--bucket") + 1], "acme-dev-s3-artifact")
        self.assertEqual(upload[upload.index("--key") + 1], "lambda/function.zip")
        local = (workspace.root / "local.auto.tfvars").read_text()
        self.assertIn('artifact_object_version = "3HL4kqtJlcpXroDTDmJ.rmSpXd3dIbrHY"', local)
        self.assertEqual(local.count("artifact_object_version"), 1)
        self.assertFalse((workspace.root / run.PLAN_FILE).exists())

    def test_existing_bucket_skips_apply(self):
        workspace = self.workspace()
        code, _ = self.publish(workspace)
        self.assertEqual(code, 0)
        self.assertNotIn("apply", [c[2] for c in workspace.calls() if c[0] == "terraform" and len(c) > 2])

    def test_refusals_change_nothing(self):
        workspace = self.workspace()
        code, messages = self.publish(workspace, answer="yes", env=dict(workspace.env, FAKE_TF_EXIT_PLAN="2"))
        self.assertEqual((code, messages[-1]), (1, "Not confirmed; nothing was changed."))
        self.assertFalse([c for c in workspace.calls() if c[1:3] == ["s3api", "put-object"]])
        wrong = self.workspace(dict(AWS_OK, **{"sts get-caller-identity": {"Account": "999988887777"}}))
        self.assertEqual(self.publish(wrong)[0], 1)
        self.assertFalse([c for c in wrong.calls() if c[1:3] == ["s3api", "put-object"]])
        unversioned = self.workspace(dict(AWS_OK, **{"s3api put-object": {"ETag": "x"}}))
        self.assertEqual(self.publish(unversioned)[0], 1)
        self.assertIn("your-uploaded-object-version-id", (unversioned.root / "local.auto.tfvars").read_text())

    def test_only_serverless_api(self):
        workspace = Workspace()
        self.addCleanup(workspace.close)
        messages = []
        self.assertEqual(run.run("platform", "publish-artifact", workspace.terraform, workspace.aws, services=workspace.services,
                                 env=workspace.env, confirm=lambda _p: "x", out=messages.append), 1)
        self.assertEqual(workspace.calls(), [])


class EmptyBucketTests(unittest.TestCase):
    VERSIONS = {"Versions": [{"Key": "lambda/function.zip", "VersionId": "v1"}, {"Key": "lambda/function.zip", "VersionId": "v2"}],
                "DeleteMarkers": [{"Key": "old.zip", "VersionId": "m1"}], "IsTruncated": False}
    LOCAL = f'project = "acme"\naws_account_id = "{ACCOUNT}"\n'

    def services(self, aws_extra=None):
        responses = dict(AWS_OK, **{"s3api list-object-versions": self.VERSIONS, "s3api delete-objects": {}})
        responses.update(aws_extra or {})
        services = Services({}, {"serverless-api": self.LOCAL}, aws=responses)
        self.addCleanup(services.close)
        return services

    def empty(self, services, bucket="acme-dev-s3-artifact", answer="acme-dev-s3-artifact", env=None):
        messages = []
        code = empty_bucket.empty_bucket(bucket, services.aws, services.services, env or services.env, lambda _p: answer, messages.append)
        return code, messages

    def test_deletes_every_version_and_marker_after_confirmation(self):
        from unittest.mock import patch
        original = empty_bucket.aws_json
        for remaining in ([], [self.VERSIONS["DeleteMarkers"][0]]):
            with self.subTest(remaining=bool(remaining)):
                services = self.services()
                lists = 0
                observed = []

                def readback(aws, args, env):
                    nonlocal lists
                    observed.append(args)
                    if args[:2] == ["s3api", "list-object-versions"]:
                        lists += 1
                        if lists == 3:
                            return {"IsTruncated": False, "DeleteMarkers": remaining}
                    return original(aws, args, env)

                with patch.object(empty_bucket, "aws_json", side_effect=readback):
                    code, messages = self.empty(services)
                self.assertEqual(lists, 3)
                self.assertEqual(code, int(bool(remaining)))
                for args in observed:
                    self.assertEqual(args[args.index("--expected-bucket-owner") + 1], ACCOUNT)
                delete, = [c for c in services.calls() if c[1:3] == ["s3api", "delete-objects"]]
                batch = json.loads(delete[delete.index("--delete") + 1])
                self.assertEqual(sorted(o["VersionId"] for o in batch["Objects"]), ["m1", "v1", "v2"])
                self.assertIn("still contains" if remaining else "Deleted 3", messages[-1])

    def test_refusals_delete_nothing(self):
        for bucket, answer, env_extra in [("other-bucket", "other-bucket", {}), ("other-dev-s3-artifact", "other-dev-s3-artifact", {}),
                                          ("acme-dev-s3-artifact", "yes", {}), ("acme-dev-s3-artifact", "acme-dev-s3-artifact", {"CLAUDE_CODE_REMOTE": "true"})]:
            services = self.services()
            code, _ = self.empty(services, bucket, answer, dict(services.env, **env_extra))
            self.assertEqual(code, 1, bucket + answer)
            self.assertFalse([c for c in services.calls() if c[1:3] == ["s3api", "delete-objects"]])

    def test_wrong_account_and_failed_deletes(self):
        wrong = self.services({"sts get-caller-identity": {"Account": "999988887777"}})
        self.assertEqual(self.empty(wrong)[0], 1)
        self.assertFalse([c for c in wrong.calls() if c[1:3] == ["s3api", "list-object-versions"]])
        failing = self.services({"s3api delete-objects": {"Errors": [{"Key": "x", "Code": "AccessDenied"}]}})
        code, messages = self.empty(failing)
        self.assertEqual(code, 1)
        self.assertIn("AccessDenied", messages[-1])

# GUARD-01 candidate: four fixed test IDs, fourteen supplied witness cases.
import copy
from datetime import datetime, timezone

class StateBindingCases:
    def setUp(self):
        self.a={'status':'APPROVED','approval_id':'AP-FIXTURE','operation_id':'fixture-operation','issued_at':'2026-11-29T10:00:00Z','expires_at':'2026-11-29T11:00:00Z','root':'network','action':'apply','scope':{'project':'demo','environment':'dev','partition':'aws','account_id':'000000000000','region':'ca-central-1'},'backend_kind':'S3','backend_identity':'s3://fixture-bucket/demo/dev/ca-central-1/network/terraform.tfstate?region=ca-central-1&owner=000000000000','state_presence':'PRESENT','state_lineage':'fixture-lineage','state_serial':7,'plan_sha256':'a'*64,'effective_input_sha256':'b'*64,'provider_lock_sha256':'c'*64,'source_commit':'d'*40,'source_tree':'e'*40,'addresses_sha256':'f'*64}
        self.o={**copy.deepcopy(self.a),'retrieved_at':'2026-11-29T10:25:00Z','plan_verification':'PASS'};self.hash=preflight.canonical(self.a)
    def run_case(self,**kw):return preflight.verify_plan_binding(**({'catalog':preflight.load_root_catalog(),'catalog_digest':preflight.ROOT_CATALOG_CANONICAL_SHA256,'approval':self.a,'expected_approval_digest':self.hash,'observed':self.o,'now':datetime(2026,11,29,10,30,tzinfo=timezone.utc)}|kw))
    def case_G01_catalog_and_binding(self):self.assertEqual(len(preflight.check_catalog(preflight.load_root_catalog(),preflight.ROOT_CATALOG_CANONICAL_SHA256)),20);self.assertEqual(self.run_case(),'STATE_BINDING_MATCH')
    def case_G02_approval_anchor(self):
        self.a['state_serial']=8
        with self.assertRaisesRegex(preflight.Rejected,'approval_anchor'):self.run_case()
    def case_G03_expired(self):
        with self.assertRaisesRegex(preflight.Rejected,'approval_freshness'):self.run_case(now=datetime(2026,11,29,11,1,tzinfo=timezone.utc))
    def case_G04_apply_destroy(self):
        self.o['action']='destroy'
        with self.assertRaisesRegex(preflight.Rejected,'operation_mismatch'):self.run_case()
    def case_G05_root(self):
        self.o['root']='other'
        with self.assertRaisesRegex(preflight.Rejected,'binding:root'):self.run_case()
    def case_G06_key(self):
        self.o['backend_identity']+='wrong'
        with self.assertRaisesRegex(preflight.Rejected,'binding:backend_identity'):self.run_case()
    def case_G07_presence(self):
        self.o['state_presence']='ABSENT'
        with self.assertRaisesRegex(preflight.Rejected,'binding:state_presence'):self.run_case()
    def case_G08_lineage(self):
        self.o['state_lineage']='different'
        with self.assertRaisesRegex(preflight.Rejected,'binding:state_lineage'):self.run_case()
    def case_G09_serial(self):
        self.o['state_serial']=8
        with self.assertRaisesRegex(preflight.Rejected,'binding:state_serial'):self.run_case()
    def case_G10_saved_plan(self):
        self.o['plan_sha256']='0'*64
        with self.assertRaisesRegex(preflight.Rejected,'binding:plan_sha256'):self.run_case()
    def case_G11_address(self):
        self.o['addresses_sha256']='0'*64
        with self.assertRaisesRegex(preflight.Rejected,'binding:addresses_sha256'):self.run_case()
    def case_G12_wrong_catalog(self):
        with self.assertRaisesRegex(preflight.Rejected,'catalog_digest'):self.run_case(catalog_digest='0'*64)
    def case_G13_failed_plan(self):
        self.o['plan_verification']='FAIL'
        with self.assertRaisesRegex(preflight.Rejected,'plan_not_verified'):self.run_case()
    def case_G14_scope(self):
        self.o['scope']['account_id']='111111111111'
        with self.assertRaisesRegex(preflight.Rejected,'binding:scope'):self.run_case()



class GuardContractTests(StateBindingCases, unittest.TestCase):
    def run_cases(self, methods):
        for name in methods:
            with self.subTest(witness=name):
                self.setUp()
                getattr(self, name)()

    def test_CI10_catalog_bytes_and_digest(self):
        self.run_cases(('case_G01_catalog_and_binding', 'case_G12_wrong_catalog'))
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "root_catalog.json"
            path.write_bytes(Path(preflight.__file__).with_name("root_catalog.json").read_bytes() + b"\n")
            with self.assertRaisesRegex(preflight.Rejected, "catalog_file_digest"):
                preflight.load_root_catalog(path)

    def test_CI11_unknown_root(self):
        self.run_cases(('case_G05_root',))
        with self.assertRaisesRegex(preflight.PreflightError, "unknown_root"):
            preflight.root_directory("not-a-root")

    def test_CI12_backend_action_state_refusals(self):
        self.run_cases(('case_G04_apply_destroy', 'case_G06_key', 'case_G07_presence', 'case_G14_scope'))

        with self.subTest(witness="environment-override"):
            workspace = Workspace()
            self.addCleanup(workspace.close)
            for key in ("TF_CLI_CONFIG_FILE", "TF_CLI_ARGS_init", "TF_PLUGIN_CACHE_DIR", "AWS_PROFILE", "TF_DATA_DIR"):
                with self.assertRaisesRegex(preflight.Rejected, "terraform_environment_override"):
                    run.run("platform", "apply", workspace.terraform, workspace.aws, services=workspace.services,
                            env=dict(workspace.env, **{key: "unexpected"}))
            self.assertEqual(workspace.calls(), [])
            self.assertNotIn("UNRELATED_VALUE", preflight.terraform_environment(workspace.root, {"UNRELATED_VALUE": "ignored"}))
            (workspace.root / "override.tf").write_text("terraform {}\n")
            with self.assertRaisesRegex(preflight.Rejected, "unexpected_backend_override"):
                run.run("platform", "apply", workspace.terraform, workspace.aws, services=workspace.services, env=workspace.env)
            self.assertEqual(workspace.calls(), [])

        with self.subTest(witness="protected-state-bucket"):
            local = f'project = "acme"\naws_account_id = "{ACCOUNT}"\n'
            services = Services({}, {}, aws=dict(AWS_OK, **{"s3api list-object-versions": EmptyBucketTests.VERSIONS}))
            self.addCleanup(services.close)
            root = services.services / "tfstate"
            root.mkdir()
            (root / preflight.LOCAL_FILE).write_text(local)
            messages = []
            self.assertEqual(empty_bucket.empty_bucket("acme-dev-s3-tfstate", services.aws, services.services,
                             services.env, lambda _: self.fail("must not ask approval"), messages.append), 1)
            self.assertIn("protected State bucket", messages[-1])
            self.assertFalse(any(c[1:3] == ["s3api", "delete-objects"] for c in services.calls()))

    def test_CI13_saved_plan_and_approval_binding(self):
        self.run_cases(('case_G02_approval_anchor', 'case_G03_expired', 'case_G08_lineage', 'case_G09_serial', 'case_G10_saved_plan', 'case_G11_address', 'case_G13_failed_plan'))
        with self.subTest(path="actual-observer-positive"):
            guard_observer_fixture(self)
        with self.subTest(path="actual-observer-state-changed"):
            guard_observer_fixture(self, mutate=True)
        for seconds, accepted in ((1, True), (900, True), (0, False), (901, False), (3600, False)):
            with self.subTest(path="approval-duration", seconds=seconds):
                guard_duration_fixture(self, seconds, accepted)
        guard_archive_matrix(self)
        for mode in ("valid", "absent", "serial-changed", "source-mismatch"):
            with self.subTest(path="trusted-network-origin", mode=mode):
                guard_network_origin_fixture(self, mode)



# Test-only adapter for the pre-GUARD fake executables. Their original trace
# stays init/console/plan/apply. The synthetic observation seam below is scoped
# to the old wrapper tests; CI13 separately exercises the actual observer.
# No runtime code consults these fixture names or flags.
from unittest.mock import patch as guard_patch
from datetime import timedelta
import hashlib
import zipfile


def guard_network_origin_fixture(test, mode):
    """Read actual adapter Git/State metadata; only Terraform is a fake executable."""
    values = {"project": "acme", "aws_account_id": ACCOUNT}
    workspace = Workspace(root_name="network", values=values,
                          local=f'project = "acme"\naws_account_id = "{ACCOUNT}"\n')
    test.addCleanup(workspace.close)
    root, repo = workspace.root, workspace.services.parents[3]
    subprocess.run(["git", "-C", str(repo), "add", ".gitignore", str(root / "variables.tf")], check=True)
    subprocess.run(["git", "-C", str(repo), "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
                    "commit", "-qm", "network fixture"], check=True)
    commit = subprocess.check_output(["git", "-C", str(repo), "rev-parse", "HEAD"], text=True).strip()
    lineage = "12345678-1234-1234-1234-123456789012"
    v1 = {"interface_version": 1, "scope": {"environment": "dev", "partition": "aws", "region": "ca-central-1", "account_id": ACCOUNT},
          "vpc_id": "vpc-12345678", "vpc_cidr": "10.0.0.0/16", "private_subnet_ids": {"private1": "subnet-12345678"},
          "public_subnet_ids": {}, "subnet_azs": {"private": {"private1": "ca-central-1a"}, "public": {}},
          "private_route_table_id": None, "private_route_table_ids_by_az": {"ca-central-1a": "rtb-12345678"},
          "private_route_table_ids_by_subnet": {"private1": "rtb-12345678"}, "public_route_table_id": None,
          "internet_gateway_id": None, "nat_gateway_ids_by_az": {}, "nat_eips_by_az": {},
          "endpoint_ids": {"gateway": {}, "interface": {}}, "routing_mode": "per_az"}
    v2 = {**copy.deepcopy(v1), "interface_version": 2, "scope": {**v1["scope"], "project": "acme"},
          "subnet_az_ids": {"private": {"private1": "cac1-az1"}, "public": {}}}
    now = datetime(2026, 11, 30, 14, 0, tzinfo=timezone.utc)
    binding = {"schema_version": 1, "v1_payload_sha256": preflight.canonical(v1), "v2_payload_sha256": preflight.canonical(v2),
               "deployment_scope": v2["scope"], "state_identity": {"root": "network", "backend_kind": "LOCAL",
               "state_key": "terraform.tfstate", "lineage": lineage}, "source_commit": commit if mode != "source-mismatch" else "0" * 40,
               "issued_at": "2026-11-30T13:00:00Z", "expires_at": "2026-11-30T15:00:00Z", "vpc_id": v1["vpc_id"],
               "subnet_bindings": {"private1": {"tier": "private", "subnet_id": "subnet-12345678", "az_name": "ca-central-1a",
               "az_id": "cac1-az1", "route_table_id": "rtb-12345678"}}, "evidence_refs": ["EV-FIXTURE"], "readiness": "READY"}
    actual = subprocess.run
    trace = []
    def fake_readback(argv, *args, **kwargs):
        if argv[0] == workspace.terraform and argv[1:3] == ["state", "pull"]:
            trace.append("state-pull")
            doc = {"version": 4, "lineage": lineage, "serial": 4 if mode == "serial-changed" and len(trace) == 2 else 3}
            return subprocess.CompletedProcess(argv, 0, "" if mode == "absent" else json.dumps(doc), "")
        if argv[0] == workspace.terraform and "output" in argv:
            return subprocess.CompletedProcess(argv, 0, json.dumps({"network": v1, "network_v2": v2}[argv[-1]]), "")
        return actual(argv, *args, **kwargs)
    with guard_patch.object(preflight, "REPOSITORY", repo), guard_patch.object(subprocess, "run", side_effect=fake_readback):
        call = lambda: handoff.read_network_version_pair(workspace.terraform, workspace.services, workspace.env,
                                                        binding, preflight.canonical(binding), now)
        if mode == "valid":
            test.assertEqual(call(), "NETWORK_V1_V2_COMPARISON_PASS_ONLY")
            test.assertEqual(trace, ["state-pull", "state-pull"])
        else:
            reason = {"absent": "network_state_absent", "serial-changed": "network_origin_changed", "source-mismatch": "network_binding_origin"}[mode]
            with test.assertRaisesRegex(preflight.Rejected, reason):
                call()
    test.assertNotIn("apply", [arg for call in workspace.calls() for arg in call])


def guard_fixture_approval(observed, folder):
    """Synthetic Owner for offline tests only. No real approval is issued."""
    now = datetime.now(timezone.utc).replace(microsecond=0)
    stamp = lambda value: value.strftime("%Y-%m-%dT%H:%M:%SZ")
    approval = dict(observed, approval_id="AP-REGRESSION-FIXTURE", approver="OFFLINE-FIXTURE",
                    status="APPROVED", issued_at=stamp(now - timedelta(minutes=1)),
                    expires_at=stamp(now + timedelta(minutes=5)))
    path = Path(folder) / "approval.json"
    path.write_text(json.dumps(approval), encoding="utf-8")
    return path, preflight.canonical(approval)


def guard_duration_fixture(test, seconds, accepted):
    """The run-time comparison accepts only an approval that is valid for 1 to 900 seconds."""
    issued = datetime(2026, 11, 29, 10, 0, tzinfo=timezone.utc)
    stamp = lambda value: value.strftime("%Y-%m-%dT%H:%M:%SZ")
    case = StateBindingCases()
    case.setUp()
    observed = {k: v for k, v in case.o.items() if k in (*run.BINDING_FIELDS, "operation_id")} | {"purpose": "root"}
    approval = case.a | {"purpose": "root", "approver": "OFFLINE-FIXTURE", "issued_at": stamp(issued),
                         "expires_at": stamp(issued + timedelta(seconds=seconds))}
    call = lambda: run.verify_runtime_binding(approval=approval, anchor=preflight.canonical(approval), observed=observed,
                                              initial=dict(observed), now=issued)
    if accepted:
        test.assertEqual(call(), "STATE_BINDING_VERIFIED")
    else:
        with test.assertRaisesRegex(preflight.Rejected, "^approval_duration$"):
            call()


def guard_regression_run(original, *args, **kwargs):
    """Supply test-only synthetic readbacks to original wrapper tests.

    Keep the exact old fake-tool trace and assertions. All actual authorization
    code, approval file parsing, comparison and final plan digest check run.
    The fixture does not mock authorize_saved_plan or verify_runtime_binding.
    """
    with tempfile.TemporaryDirectory(prefix="guard-fixture-approval-") as folder:
        confirm = kwargs.get("confirm", input)
        emit = kwargs.get("out", print)
        receipt = {}
        def observe(root_name, root, action, plan, terraform, aws, env, operation_id, *, purpose="root"):
            values = json.loads(Path(env["FAKE_VALUES"]).read_text(encoding="utf-8"))
            addresses = sorted(run.ARTIFACT_ADDRESSES) if purpose == "artifact-bootstrap" else ["aws_fixture.resource"]
            return {"root": root_name, "action": action, "purpose": purpose, "operation_id": operation_id,
                    "scope": {"project": values["project"], "environment": "dev", "partition": "aws",
                              "region": preflight.REGION, "account_id": values["aws_account_id"]},
                    "backend_kind": "LOCAL", "backend_identity": "local:" + str((root / "terraform.tfstate").resolve()),
                    "state_presence": "PRESENT", "state_lineage": "fixture-lineage", "state_serial": 1,
                    "plan_sha256": run.digest_file(plan), "effective_input_sha256": preflight.canonical(values),
                    "provider_lock_sha256": "a" * 64, "source_commit": "b" * 40, "source_tree": "c" * 40,
                    "addresses_sha256": preflight.canonical(addresses)}
        def out(message):
            prefix = "Binding receipt for independent Owner approval: "
            if message.startswith(prefix):
                receipt["path"], receipt["anchor"] = guard_fixture_approval(json.loads(message[len(prefix):]), folder)
            emit(message)
        def answer(prompt):
            if prompt.startswith("Path to independently approved binding JSON"):
                return str(receipt["path"])
            if prompt.startswith("Owner-provided canonical approval SHA-256"):
                return receipt["anchor"]
            return confirm(prompt)
        with guard_patch.object(run, "observe_saved_plan", side_effect=observe) as observation,                 guard_patch.object(run, "authorize_saved_plan", wraps=run.authorize_saved_plan) as authorization:
            result = original(*args, **dict({k: v for k, v in kwargs.items() if k != "_guard_require_binding"}, confirm=answer, out=out))
            if kwargs.pop("_guard_require_binding", False):
                assert authorization.call_count == 1, "saved-plan authorization must run exactly once"
                assert observation.call_count == 2, "both pre/post approval observations must run"
            return result


def guard_install_regression_fixture(test_class):
    # The existing test methods and assertions are untouched. This affects only
    # the two classes whose fake plan is plain text, not a Terraform archive.
    original_setup = test_class.setUp
    def setup(self):
        original_setup(self)
        original = run.run
        require_binding = self._testMethodName in ("test_apply_runs_exact_saved_plan_after_confirmation", "test_destroy_plans_destroy")
        fixture = guard_patch.object(run, "run", side_effect=lambda *a, **k: guard_regression_run(original, *a, **k, _guard_require_binding=require_binding))
        fixture.start()
        self.addCleanup(fixture.stop)
    test_class.setUp = setup


# Terraform 1.17.0 saved-plan layout, as measured by the Owner's synthetic
# provider-free probe (probe 422c9362..., result ced91d7e...): "tfstate" holds the
# prior backend snapshot identity; "tfstate-prev" is an empty-identity stub there.
GUARD_PREVIOUS_STUB = {"version": 4, "lineage": "", "serial": 0, "resources": [], "outputs": {}}


def guard_write_plan_archive(path, state, lock_bytes, *, members=None, previous=None):
    previous = GUARD_PREVIOUS_STUB if previous is None else previous
    rows = members if members is not None else [
        ("tfplan", b"synthetic-plan-bytes"),
        ("tfstate", json.dumps(state).encode()),
        ("tfstate-prev", json.dumps(previous).encode()),
        (".terraform.lock.hcl", lock_bytes),
    ]
    with zipfile.ZipFile(path, "w") as archive:
        for name, data in rows:
            archive.writestr(name, data)


def guard_archive_matrix(test):
    """Direct verify_embedded_state cases over the measured 1.17.0 layout."""
    lock = b"fixture-lock\n"
    lock_sha = hashlib.sha256(lock).hexdigest()
    present = {"version": 4, "lineage": "fixture-lineage", "serial": 3,
               "resources": [{"mode": "managed", "type": "aws_vpc", "name": "this", "instances": []}],
               "outputs": {"vpc": {"value": "synthetic", "type": "string"}}}
    absent = {"version": 4, "lineage": "", "serial": 0, "resources": [], "outputs": {}}
    observed_present = ("PRESENT", "fixture-lineage", 3)
    observed_absent = ("ABSENT", None, None)
    with tempfile.TemporaryDirectory(prefix="guard-archive-") as folder:
        plan = Path(folder) / "case.tfplan"
        def check(name, state, observed, *, expect=None, sha=lock_sha, **kwargs):
            with test.subTest(path="archive", case=name):
                guard_write_plan_archive(plan, state, lock, **kwargs)
                if expect is None:
                    run.verify_embedded_state(plan, observed, sha)
                else:
                    with test.assertRaisesRegex(preflight.Rejected, expect):
                        run.verify_embedded_state(plan, observed, sha)
        check("present-valid", present, observed_present)
        # A nonempty previous-run state must not be rejected for its contents.
        check("present-nonempty-previous", present, observed_present, previous=present)
        check("absent-valid", absent, observed_absent)
        check("present-lineage-mismatch", present, ("PRESENT", "other-lineage", 3), expect="embedded_state_mismatch")
        check("present-serial-mismatch", present, ("PRESENT", "fixture-lineage", 4), expect="embedded_state_mismatch")
        check("absent-observed-but-plan-present", present, observed_absent, expect="embedded_absent_state_mismatch")
        check("present-observed-but-plan-absent", absent, observed_present, expect="embedded_state_mismatch")
        # The identity only in tfstate-prev (pre-correction layout) is refused.
        check("identity-only-in-previous", absent, observed_present, previous=present, expect="embedded_state_mismatch")
        check("lock-hash-mismatch", present, observed_present, sha="0" * 64, expect="embedded_provider_lock_mismatch")
        full = [("tfplan", b"p"), ("tfstate", json.dumps(present).encode()),
                ("tfstate-prev", json.dumps(GUARD_PREVIOUS_STUB).encode()), (".terraform.lock.hcl", lock)]
        for missing in ("tfplan", "tfstate", "tfstate-prev", ".terraform.lock.hcl"):
            check("missing-" + missing, present, observed_present, expect="plan_archive_members",
                  members=[row for row in full if row[0] != missing])
        check("duplicate-tfstate", present, observed_present, expect="plan_archive_members|plan_archive_unreadable",
              members=full + [("tfstate", json.dumps(present).encode())])
        check("empty-tfplan", present, observed_present, expect="plan_archive_members",
              members=[("tfplan", b"")] + full[1:])
        check("wrong-state-type", present, observed_present, expect="embedded_state_metadata",
              members=[full[0], ("tfstate", json.dumps({**present, "serial": "3"}).encode())] + full[2:])
        plan.write_bytes(b"not-a-zip")
        with test.subTest(path="archive", case="unreadable-archive"):
            with test.assertRaisesRegex(preflight.Rejected, "plan_archive_unreadable"):
                run.verify_embedded_state(plan, observed_present, lock_sha)


def guard_observer_fixture(test, *, mutate=False):
    """CI13: actual observation/authorization on fake local state/plan bytes.

    Only Terraform show/state-pull are replaced by explicit offline responses.
    The original fake console, caller identity and local Git commands remain.
    """
    workspace = Workspace()
    test.addCleanup(workspace.close)
    root = workspace.root
    repo = workspace.services.parents[3]
    lock = root / ".terraform.lock.hcl"
    lock.write_bytes(b"fixture-lock\n")
    subprocess.run(["git", "-C", str(repo), "add", ".gitignore", str(root / "variables.tf"), str(lock)], check=True, capture_output=True)
    subprocess.run(["git", "-C", str(repo), "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
                    "commit", "-qm", "offline fixture"], check=True, capture_output=True)
    state = {"version": 4, "lineage": "fixture-lineage", "serial": 3, "resources": [], "outputs": {}}
    (root / "terraform.tfstate").write_text(json.dumps(state), encoding="utf-8")
    # The baseline fake gitignore omits state. Add the fixture state to the
    # repository-local exclude (not tracked, no source identity change).
    with (repo / ".git/info/exclude").open("a") as stream:
        stream.write("\n*.tfstate\n")
    plan = root / run.PLAN_FILE
    guard_write_plan_archive(plan, state, lock.read_bytes())
    doc = {"errored": False, "complete": True, "applyable": True,
           "variables": {k: {"value": v} for k, v in PLATFORM.items()},
           "resource_changes": [{"mode": "managed", "address": "module.fixture.aws_vpc.this",
                                 "change": {"actions": ["create"]}}]}
    trace = []
    actual = subprocess.run
    def fake_readback(argv, *args, **kwargs):
        if argv[0] == workspace.terraform and argv[1:2] == ["show"]:
            trace.append("show")
            return subprocess.CompletedProcess(argv, 0, json.dumps(doc), "")
        if argv[0] == workspace.terraform and argv[1:3] == ["state", "pull"]:
            trace.append("state-pull")
            value = dict(state, serial=4) if mutate and trace.count("state-pull") == 2 else state
            return subprocess.CompletedProcess(argv, 0, json.dumps(value), "")
        return actual(argv, *args, **kwargs)
    receipts = {}
    with tempfile.TemporaryDirectory(prefix="guard-observer-approval-") as folder:
        def out(message):
            prefix = "Binding receipt for independent Owner approval: "
            if message.startswith(prefix):
                receipts["path"], receipts["anchor"] = guard_fixture_approval(json.loads(message[len(prefix):]), folder)
        def confirm(prompt):
            return str(receipts["path"]) if prompt.startswith("Path to independently approved binding JSON") else receipts["anchor"]
        with guard_patch.object(preflight, "REPOSITORY", repo), guard_patch.object(subprocess, "run", side_effect=fake_readback):
            call = lambda: run.authorize_saved_plan("platform", root, "apply", plan, workspace.terraform,
                                                    workspace.aws, workspace.env, confirm, out)
            if mutate:
                with test.assertRaisesRegex(preflight.Rejected, "embedded_state_mismatch"):
                    call()
            else:
                test.assertEqual(call(), "STATE_BINDING_VERIFIED")
        test.assertEqual(trace, ["show", "state-pull", "show", "state-pull"])
        test.assertNotIn("apply", [arg for call in workspace.calls() for arg in call])


# Inject synthetic environment variables solely in tests, after the actual
# allowlist validation. No runtime switch or fake-variable exception exists.
def guard_install_environment_fixture(test_class):
    original_setup = test_class.setUp
    def setup(self):
        original_setup(self)
        actual = preflight.terraform_environment
        def test_environment(root, env=None, **kwargs):
            clean = actual(root, env, **kwargs)
            clean.update({k: v for k, v in (env or {}).items() if k.startswith("FAKE_")})
            return clean
        fixture = guard_patch.object(preflight, "terraform_environment", side_effect=test_environment)
        fixture.start()
        self.addCleanup(fixture.stop)
    test_class.setUp = setup


for test_class in (PreflightTests, BackendTests, AutomationRefusalTests, RunTests, HandoffTests,
                   TunnelTests, PublishArtifactTests, EmptyBucketTests, GuardContractTests):
    guard_install_environment_fixture(test_class)
del test_class

# These names are the original unittest classes; only their fixture is extended.
guard_install_regression_fixture(RunTests)
guard_install_regression_fixture(PublishArtifactTests)

# The same entry point is used by Full CI and PR Safety CI.
if __name__ == "__main__":
    from test_guard_g2_004_adapter import run_formal
    run_formal(sys.modules[__name__])
