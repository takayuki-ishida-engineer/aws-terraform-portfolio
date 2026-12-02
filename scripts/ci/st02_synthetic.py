"""Replay the reviewed Serverless API address chains with a built-in offline provider.

AWS resource addresses are aliased to terraform_data for this test. The replay
checks Terraform move semantics and zero-diff plans, independent of AWS behavior.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory

from main_fu_registry import TF_SHA256

ROOT = Path(__file__).resolve().parents[2]
LEGACY = "infra/services/dev/ca-central-1/serverless-api"
STACK = "infra/stacks/serverless-api"
MODULES = {
    "artifact_bucket": ("aws_s3_bucket", "aws_s3_bucket_versioning", "aws_s3_bucket_public_access_block",
                        "aws_s3_bucket_ownership_controls", "aws_s3_bucket_server_side_encryption_configuration",
                        "aws_s3_bucket_policy"),
    "secret_metadata": ("aws_secretsmanager_secret",),
    "lambda_workload": ("aws_iam_role", "aws_iam_role_policy", "aws_cloudwatch_log_group", "aws_lambda_function"),
    "http_api": ("aws_cloudwatch_log_group", "aws_apigatewayv2_api", "aws_apigatewayv2_integration",
                 "aws_apigatewayv2_route", "aws_lambda_permission", "aws_apigatewayv2_stage"),
}
HISTORIC = {
    "module.lambda_function.aws_lambda_function.this": "module.lambda_workload.aws_lambda_function.this",
    "module.lambda_execution_role.aws_iam_role.this": "module.lambda_workload.aws_iam_role.this",
    "module.lambda_execution_role.aws_iam_role_policy.this": "module.lambda_workload.aws_iam_role_policy.this",
    "module.lambda_logs.aws_cloudwatch_log_group.this": "module.lambda_workload.aws_cloudwatch_log_group.this",
    "module.api_access_logs.aws_cloudwatch_log_group.this": "module.http_api.aws_cloudwatch_log_group.this",
}
OUTPUTS = {"api_invoke_url", "api_id", "lambda_function_name", "lambda_function_arn", "artifact_bucket_name",
           "secret_metadata_arn", "lambda_log_group_name", "api_access_log_group_name"}


def expect(condition, code):
    if not condition:
        raise ValueError(code)


def alias(address):
    return re.sub(r"\.(aws_[a-z0-9_]+)\.this$", r".terraform_data.\1", address)


def replay(binary):
    with binary.open("rb") as stream:
        expect(hashlib.file_digest(stream, "sha256").hexdigest() == TF_SHA256, "st02_artifact_identity")
    read = lambda path: (ROOT / path).read_text(encoding="utf-8")
    moves = {f"module.{child}": f"module.serverless_api.module.{child}" for child in MODULES}
    source = re.sub(r"#.*$", "", read(LEGACY + "/moved.tf"), flags=re.M)
    rules = re.findall(r"moved\s*\{\s*from\s*=\s*([\w.]+)\s*to\s*=\s*([\w.]+)\s*}", source)
    expect(not re.sub(r"moved\s*\{[^}]+\}", "", source).strip()
           and len(rules) == len(HISTORIC) + len(moves) and dict(rules) == (HISTORIC | moves), "st02_moved_inventory")
    expect(set(re.findall(r'^output "([^"]+)"', read(LEGACY + "/outputs.tf"), re.M)) == OUTPUTS, "st02_root_outputs")
    expect(set(re.findall(r'^output "([^"]+)"', read(STACK + "/outputs.tf"), re.M)) == OUTPUTS | {"verification"},
           "st02_stack_outputs")

    cases = {}
    for child, types in MODULES.items():
        for kind in types:
            old = f"module.{child}.{kind}.this"
            new = f"module.serverless_api.{old}"
            cases[old] = (new, f"synthetic-{child}-{kind}")
    backwards = {current: old for old, current in HISTORIC.items()}
    results = {}
    for name, prior in (("current_layout", {}), ("historical_layout", backwards)):
        with TemporaryDirectory(prefix="st02-synthetic-") as scratch:
            work = Path(scratch)
            cli = work / "terraform.rc"
            empty = work / "plugins"
            empty.mkdir()
            cli.write_text(f'provider_installation {{ filesystem_mirror {{ path = "{empty}" }} }}\n')
            env = {"PATH": "/usr/bin:/bin", "HOME": scratch, "TF_CLI_CONFIG_FILE": str(cli),
                   "TF_DATA_DIR": str(work / ".terraform"), "TF_IN_AUTOMATION": "1",
                   "CHECKPOINT_DISABLE": "1", "AWS_EC2_METADATA_DISABLED": "true"}
            (work / "stack").mkdir()
            for child, types in MODULES.items():
                (work / "stack" / child).mkdir()
                resources = {kind: {"input": cases[f"module.{child}.{kind}.this"][1]} for kind in types}
                (work / "stack" / child / "main.tf.json").write_text(json.dumps({"resource":{"terraform_data":resources}}))
            (work / "stack/main.tf.json").write_text(json.dumps({"module": {
                child: {"source": "./" + child} for child in MODULES}}))
            (work / "main.tf.json").write_text(json.dumps({
                "module": {"serverless_api": {"source": "./stack"}},
                "output": {key: {"value": "synthetic-" + key} for key in sorted(OUTPUTS)},
            }))
            (work / "moved.tf").write_text("".join(f"moved {{\n from = {alias(old)}\n to = {alias(new)}\n}}\n"
                                                 for old, new in rules))
            synthetic_state = {"version": 4, "terraform_version": "1.17.0", "serial": 1,
                               "lineage": "00000000-0000-0000-0000-000000000000",
                               "outputs": {key: {"type": "string", "value": "synthetic-" + key} for key in OUTPUTS},
                               "resources": []}
            expected = {}
            for old, (new, value) in cases.items():
                initial = alias(prior.get(old, old))
                module, _, kind = initial.rsplit(".", 2)
                attrs = {"id": value, "input": {"value": value, "type": "string"},
                         "output": {"value": value, "type": "string"}, "triggers_replace": None}
                synthetic_state["resources"].append({"module": module, "mode":"managed", "type":"terraform_data",
                    "name":kind, "provider": 'provider["terraform.io/builtin/terraform"]',
                    "instances":[{"schema_version":0, "attributes":attrs}]})
                expected[alias(new)] = initial, value
            state = work / "terraform.tfstate"
            state.write_text(json.dumps(synthetic_state))
            original = state.read_bytes()

            def terraform(*args):
                result = subprocess.run([str(binary), *args], cwd=work, env=env, capture_output=True, check=False)
                expect(result.returncode == 0, f"st02_{args[0]}_exit_{result.returncode}")
                return result.stdout

            terraform("init", "-backend=false", "-input=false", "-no-color")
            terraform("plan", "-refresh=false", "-input=false", "-no-color", "-out=synthetic.tfplan")
            report = json.loads(terraform("show", "-json", "synthetic.tfplan"))
            changes = report["resource_changes"]
            expect(len(changes) == len(expected) and {row["address"] for row in changes} == set(expected),
                   "st02_plan_inventory")
            for row in changes:
                previous, ident = expected[row["address"]]
                change = row["change"]
                expect(row["previous_address"] == previous and change["actions"] == ["no-op"]
                       and change["before"] == change["after"] and change["after"]["id"] == ident
                       and change.get("importing") is None, "st02_plan_changed_identity")
            outputs = report["output_changes"]
            expect(set(outputs) == OUTPUTS and all(row["actions"] == ["no-op"]
                   and row["before"] == row["after"] == "synthetic-" + key for key, row in outputs.items()),
                   "st02_output_changes")
            expect(state.read_bytes() == original, "st02_fixture_state_changed")
            results[name] = {"resource_no_ops": len(changes), "output_no_ops": len(outputs)}
    return {"status": "SYNTHETIC_ALIAS_PLAN", "cases": results, "moved_blocks": len(rules), "aws_provider": False}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--terraform", type=Path, required=True)
    print(json.dumps(replay(parser.parse_args().terraform.resolve()), sort_keys=True))
