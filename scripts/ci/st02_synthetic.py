"""Replay the reviewed Serverless API address chains with a built-in offline provider.

AWS resource addresses are aliased to terraform_data for this test. The replay
checks Terraform move semantics and zero-diff plans, independent of AWS behavior.
"""
import argparse
import gzip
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


AWS_COMPARISON_BASE = "9eaf64c91d5732add30ccd8f6ac728db5699c437"
AWS_COMPARISON_INFRA = "7dcb7c9828d79e8b6a407a1ad9101964114c608f"
MOCK_CASES = {"baseline_parity", "exact_secret_read_parity"}
AWS_MOCK_RECEIPTS = (
    "9387463c1203ccc9130c7a0ecd051029e5831fb24ce273db83904938c231dae2",
    "585f09ec239f9e2bb0543eb2fb97bef3f2bf47e2988594a2853ab364443da591",
)
AWS_CHILDREN = ("s3_artifact_bucket", "secrets_manager", "lambda_workload", "api_gateway_http")
# Unset optional+computed fields whose values the mock fabricates. All remaining
# optional fields, including explicit security settings, must compare exactly.
UNSET_COMPUTED = {
    "aws_s3_bucket": {"acceleration_status", "region", "request_payer"},
    "aws_cloudwatch_log_group": {"region", "name_prefix"},
    "aws_iam_role": {"id", "name_prefix"},
    "aws_lambda_function": {"region", "code_sha256", "id", "source_code_hash"},
    "aws_secretsmanager_secret": {"region", "policy", "name_prefix"},
}


def verify_aws_composition(repository):
    """Bind the unset-field claims to the original source and unchanged children."""
    def git(*args):
        return subprocess.check_output(["git", "--no-replace-objects", "-C", str(repository), *args])
    expect(git("rev-parse", "HEAD:infra").decode().strip() == AWS_COMPARISON_INFRA, "st02_comparison_infra")
    old = git("show", AWS_COMPARISON_BASE + ":" + LEGACY + "/main.tf")
    stack = git("show", "HEAD:" + STACK + "/main.tf")
    expect(old.replace(b'source = "../../../../modules/', b'source = "../../modules/') == stack,
           "st02_stack_source_parity")
    fixed = [LEGACY + "/" + name for name in ("providers.tf", "backend.tf", "variables.tf", "versions.tf",
                                             "terraform.tfvars", "features.auto.tfvars", ".terraform.lock.hcl")]
    fixed.extend("infra/modules/" + name for name in AWS_CHILDREN)
    for path in fixed:
        expect(git("rev-parse", AWS_COMPARISON_BASE + ":" + path) == git("rev-parse", "HEAD:" + path),
               "st02_child_or_root_source:" + path)
    return len(fixed)


def provider_plan_index(events):
    plans = {}
    summaries = [r["test_summary"] for r in events if r.get("type") == "test_summary"]
    expect(summaries == [{"status":"pass","passed":2,"failed":0,"errored":0,"skipped":0}], "st02_aws_mock_summary")
    for item in events:
        if item.get("type") != "test_plan":
            continue
        name = item["@testrun"]
        expect(name in MOCK_CASES and name not in plans, "st02_aws_case")
        plans[name] = item["test_plan"]
    expect(plans.keys() == MOCK_CASES, "st02_aws_missing_case")
    return plans


def compare_aws_plans(old, new):
    old, new = provider_plan_index(old), provider_plan_index(new)
    results = {}
    expected = {f"module.{child}.{kind}.this" for child, types in MODULES.items() for kind in types}
    for case in sorted(MOCK_CASES):
        before, after = old[case], new[case]
        expect(set(before["output_changes"]) == OUTPUTS
               and before["output_changes"] == after["output_changes"], "st02_aws_outputs")
        expect(before["provider_schemas"] == after["provider_schemas"], "st02_aws_provider_schemas")
        provider = "registry.terraform.io/hashicorp/aws"
        schemas = before["provider_schemas"][provider]["resource_schemas"]
        resources = {item["address"]: item for item in before["resource_changes"]}
        successors = {item["address"]: item for item in after["resource_changes"]}
        expect(set(resources) == expected and len(before["resource_changes"]) == len(expected)
               and set(successors) == {"module.serverless_api." + address for address in expected}
               and len(after["resource_changes"]) == len(expected), "st02_aws_resource_inventory")
        generated = set()
        for address, current in resources.items():
            successor = successors["module.serverless_api." + address]
            kind = current["type"]
            expect(all(current[field] == successor[field] for field in ("provider_name", "mode", "name", "type"))
                   and current["provider_name"] == provider and current["mode"] == "managed", "st02_aws_identity")
            left, right = current["change"], successor["change"]
            expect(left["actions"] == right["actions"] == ["create"], "st02_aws_empty_state_actions")
            expect({k:v for k,v in left.items() if k != "after"} == {k:v for k,v in right.items() if k != "after"},
                   "st02_aws_change_metadata")
            attrs = schemas[kind]["block"]["attributes"]
            lv, rv = left["after"], right["after"]
            expect(lv.keys() == rv.keys(), "st02_aws_attribute_inventory")
            for name in lv:
                if lv[name] == rv[name]:
                    continue
                schema = attrs.get(name, {})
                is_mock_generated = (schema.get("computed") is True and not schema.get("required")
                                     and (not schema.get("optional") or name in UNSET_COMPUTED.get(kind, set())))
                expect(is_mock_generated, f"st02_aws_configured_value:{address}:{name}")
                generated.add(kind + "." + name)
        results[case] = {"resource_count":len(resources), "output_count":len(OUTPUTS),
                         "mock_generated_differences":sorted(generated)}
    return results


def aws_parity_from_receipts(old, new):
    fixed = verify_aws_composition(ROOT)
    for path, pin in zip((old, new), AWS_MOCK_RECEIPTS, strict=True):
        with path.open("rb") as receipt:
            expect(hashlib.file_digest(receipt, "sha256").hexdigest() == pin, "st02_aws_receipt_pin")
    with gzip.open(old, "rt", encoding="utf-8") as old_file, gzip.open(new, "rt", encoding="utf-8") as new_file:
        results = compare_aws_plans(json.load(old_file), json.load(new_file))
    return {"status":"AWS_PROVIDER_MOCK_PARITY", "provider":"6.72.0", "terraform":"1.17.0",
            "mode":"EMPTY_SYNTHETIC_STATE", "baseline":AWS_COMPARISON_BASE, "infra_tree":AWS_COMPARISON_INFRA,
            "cases":results, "exact_source_boundaries":fixed}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--terraform", type=Path)
    source.add_argument("--aws-plan-receipts", nargs=2, type=Path, metavar=("LEGACY_GZIP", "STACK_GZIP"))
    args = parser.parse_args()
    report = (replay(args.terraform.resolve()) if args.terraform else aws_parity_from_receipts(*args.aws_plan_receipts))
    print(json.dumps(report, sort_keys=True))
