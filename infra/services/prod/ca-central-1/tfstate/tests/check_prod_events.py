"""Verify the PROD state bucket root from actual mock plans, offline.

1. Native events: every expected run passes and each positive plan holds exactly the reviewed bucket settings.
2. Independent captures: each rejected value and each missing input runs alone, without expect_failures, in a
   copy of the initialized root without input values. Its own diagnostic must stop the run before any plan.
3. --self-test: semantic mutations and capture failures must be rejected.
No State file, backend or AWS API is used.
"""
import argparse
import copy
import json
import os
import re
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parents[4] / "scripts/terraform-testing"))
from isolated_root import tfvars_free_copy  # noqa: E402

BUCKET = "test-prod-s3-tfstate"
ARN = "arn:aws:s3:::" + BUCKET
RESOURCES = {
    "aws_s3_bucket.this", "aws_s3_bucket_versioning.this", "aws_s3_bucket_public_access_block.this",
    "aws_s3_bucket_ownership_controls.this", "aws_s3_bucket_server_side_encryption_configuration.this",
    "aws_s3_bucket_lifecycle_configuration.this", "aws_s3_bucket_policy.this",
}
POLICY = {
    "Version": "2012-10-17",
    "Statement": [
        {"Sid": "DenyInsecureTransport", "Effect": "Deny", "Principal": "*", "Action": "s3:*",
         "Resource": [ARN, ARN + "/*"], "Condition": {"Bool": {"aws:SecureTransport": "false"}}},
        {"Sid": "DenyOutdatedTls", "Effect": "Deny", "Principal": "*", "Action": "s3:*",
         "Resource": [ARN, ARN + "/*"], "Condition": {"NumericLessThan": {"s3:TlsVersion": "1.2"}}},
    ],
}


def require(condition, code):
    if not condition:
        raise ValueError(code)


def only(items, code):
    require(isinstance(items, list) and len(items) == 1 and isinstance(items[0], dict), code)
    return items[0]


def check_plan(run, plan, expected):
    changes = plan.get("resource_changes") or []
    require({c.get("address") for c in changes} == RESOURCES and len(changes) == len(RESOURCES), "resource_set:" + run)
    after = {}
    for change in changes:
        require(change.get("mode") == "managed" and change["change"].get("actions") == ["create"], "create_only:" + run)
        after[change["address"]] = change["change"].get("after") or {}
    bucket = after["aws_s3_bucket.this"]
    require(bucket.get("bucket") == BUCKET and bucket.get("bucket_namespace") == "global" and bucket.get("force_destroy") is False
            and bucket.get("object_lock_enabled") is False and bucket.get("tags") == expected["tags"], "bucket:" + run)
    for address in RESOURCES - {"aws_s3_bucket.this"}:
        require(after[address].get("bucket") == BUCKET, "binding:" + address + ":" + run)
    require(only(after["aws_s3_bucket_versioning.this"].get("versioning_configuration"), "versioning_shape").get("status") == "Enabled",
            "versioning:" + run)
    block = after["aws_s3_bucket_public_access_block.this"]
    require(all(block.get(key) is True for key in ("block_public_acls", "ignore_public_acls", "block_public_policy", "restrict_public_buckets")),
            "public_access_block:" + run)
    require(only(after["aws_s3_bucket_ownership_controls.this"].get("rule"), "ownership_shape").get("object_ownership") == "BucketOwnerEnforced",
            "ownership:" + run)
    default = only(only(after["aws_s3_bucket_server_side_encryption_configuration.this"].get("rule"), "sse_shape")
                   .get("apply_server_side_encryption_by_default"), "sse_default_shape")
    require(default.get("sse_algorithm") == "AES256" and default.get("kms_master_key_id") in (None, ""), "encryption:" + run)
    rule = only(after["aws_s3_bucket_lifecycle_configuration.this"].get("rule"), "lifecycle_shape:" + run)
    require(rule.get("id") == "state-history" and rule.get("status") == "Enabled"
            and only(rule.get("noncurrent_version_expiration"), "noncurrent_shape").get("noncurrent_days") == expected["retention"]
            and only(rule.get("abort_incomplete_multipart_upload"), "abort_shape").get("days_after_initiation") == 7
            and rule.get("expiration") == [] and rule.get("transition") == [] and rule.get("noncurrent_version_transition") == [],
            "lifecycle:" + run)
    filters = only(rule.get("filter"), "filter_shape:" + run)
    require(not filters.get("prefix") and filters.get("and") == [] and filters.get("tag") == [], "lifecycle_filter:" + run)
    require(json.loads(after["aws_s3_bucket_policy.this"].get("policy", "{}")) == POLICY, "policy:" + run)


PREFIX = "module.state_bucket."
POSITIVE = {
    "bootstrap_state_bucket": {"retention": 90, "tags": {"Name": BUCKET, "service": "s3"}},
    "accepts_tag_limit": {"retention": 90, "tags": {**{f"k{i:02d}": "v" for i in range(45)}, "Name": BUCKET, "service": "s3"}},
    "caller_tags_pass_through": {"retention": 90, "tags": {"owner": "platform", "Name": BUCKET, "service": "s3"}},
}
NEGATIVE = {
    "rejects_invalid_project": "project must be 1-10 lowercase",
    "rejects_long_project": "project must be 1-10 lowercase",
    "rejects_invalid_account": "Supply the reviewed dedicated workload account identifier.",
    "rejects_too_many_tags": "tags may supply at most 45 caller keys",
    "rejects_zero_account": "Supply the reviewed dedicated workload account identifier.",
    "rejects_reserved_tag": "tags must not set project, env, service, managed or Name",
}
BACKEND_ROOTS = (
    "network",
    "platform",
    "serverless-api",
    "api",
    "developer-access",
    "registry",
    "kms",
    "access",
    "security-baseline",
    "network-protection",
    "edge",
    "database",
    "observability",
    "ops-automation",
    "backup",
    "data-streaming",
    "data-warehouse",
    "platform-addons",
    "ec2-service",
)
BACKEND_SETTINGS = {
    "bucket": BUCKET, "region": "ca-central-1", "use_lockfile": True, "encrypt": True,
    "keys": {root: f"test/prod/ca-central-1/{root}/terraform.tfstate" for root in BACKEND_ROOTS},
}


MISSING = {"missing_project": "project", "missing_account": "aws_account_id"}
INPUTS = {"project": "test", "aws_account_id": "123456789012"}
REJECTED = {
    "rejects_invalid_project": {"project": "aws-proj"},
    "rejects_long_project": {"project": "projectname1"},
    "rejects_invalid_account": {"aws_account_id": "12345"},
    "rejects_too_many_tags": {"tags": {f"k{i:02d}": "v" for i in range(46)}},
    "rejects_zero_account": {"aws_account_id": "000000000000"},
    "rejects_reserved_tag": {"tags": {"managed": "manual"}},
}


NATIVE_FILE = "tests/tfstate.tftest.hcl"
COMMON_EVENTS = {"version", "test_abstract", "test_file", "test_run", "test_summary", "diagnostic"}


def fixed_stream(events, filename, runs, plan_allowed):
    allowed = COMMON_EVENTS | ({"test_plan"} if plan_allowed else set())
    require(all(isinstance(e, dict) and isinstance(e.get("type"), str) and e["type"] in allowed
                for e in events), "event_type:" + filename)
    require([e.get("terraform") for e in events if e["type"] == "version"] == ["1.17.0"], "version:" + filename)
    abstracts = [e.get("test_abstract") for e in events if e["type"] == "test_abstract"]
    require(len(abstracts) == 1 and isinstance(abstracts[0], dict)
            and set(abstracts[0]) == {filename}, "abstract_file:" + filename)
    names = abstracts[0][filename]
    require(isinstance(names, list) and len(names) == len(runs)
            and all(isinstance(name, str) and name in runs for name in names)
            and len(set(names)) == len(runs), "abstract_runs:" + filename)
    terminals = {}
    file_terminals = []
    for event in events:
        kind = event["type"]
        if kind in ("test_file", "test_run"):
            body = event.get(kind)
            require(isinstance(body, dict) and event.get("@testfile") == filename
                    and body.get("path") == filename, "file_origin:" + filename)
            if kind == "test_file":
                require("@testrun" not in event, "file_metadata:" + filename)
            else:
                run = body.get("run")
                require(isinstance(run, str) and run in runs and event.get("@testrun") == run,
                        "run_origin:" + filename)
            progress = body.get("progress")
            require(progress in ("starting", "running", "teardown", "complete")
                    and (("status" in body) == (progress == "complete")), "progress:" + filename)
            if progress == "complete":
                if kind == "test_file":
                    file_terminals.append(body.get("status"))
                else:
                    require(run not in terminals, "duplicate_terminal:" + run)
                    terminals[run] = body.get("status")
        elif kind == "test_plan":
            require(event.get("@testfile") == filename and isinstance(event.get("@testrun"), str)
                    and event["@testrun"] in runs, "plan_origin:" + filename)
        elif kind == "diagnostic":
            require("@testfile" not in event or event["@testfile"] == filename, "diagnostic_file:" + filename)
            require("@testrun" not in event or (
                event.get("@testfile") == filename and isinstance(event["@testrun"], str)
                and event["@testrun"] in runs
            ), "diagnostic_run:" + filename)
            diag = event.get("diagnostic")
            require(isinstance(diag, dict) and diag.get("severity") in ("warning", "error"),
                    "diagnostic_shape:" + filename)
        else:
            require("@testfile" not in event and "@testrun" not in event, "global_event:" + filename)
    require(set(terminals) == runs and len(file_terminals) == 1, "terminals:" + filename)
    return terminals, file_terminals[0]


def require_summary(events, expected):
    summaries = [e.get("test_summary") for e in events if e["type"] == "test_summary"]
    require(len(summaries) == 1 and isinstance(summaries[0], dict) and summaries[0] == expected
            and all(type(summaries[0].get(key)) is int for key in ("passed", "failed", "errored", "skipped")),
            "summary")


def require_failure_diagnostic(run, diagnostic):
    detail = diagnostic.get("detail")
    require(isinstance(detail, str), "diagnostic_detail:" + run)
    if run in MISSING:
        require(diagnostic.get("summary") == "No value for required variable"
                and ('"' + MISSING[run] + '"') in detail, "required_input:" + run)
    else:
        require(diagnostic.get("summary") == "Invalid value for variable" and NEGATIVE[run] in detail,
                "negative:" + run)


def require_capture(run, payload):
    rc, events = payload
    require(rc == 1, "negative_exit:" + run)
    filename = f"oracle/{run}/rejection.tftest.hcl"
    terminals, file_status = fixed_stream(events, filename, {run}, plan_allowed=False)
    # An unmatched planning/required-variable error is moduletest.Error.
    require(terminals[run] == file_status == "error", "oracle_terminal:" + run)
    require_summary(events, {"status": "error", "passed": 0, "failed": 0, "errored": 1, "skipped": 0})
    errors = [e for e in events if e["type"] == "diagnostic" and e["diagnostic"]["severity"] == "error"]
    require(errors and all(e.get("@testfile") == filename and e.get("@testrun") == run for e in errors),
            "oracle_error_scope:" + run)
    for event in errors:
        require_failure_diagnostic(run, event["diagnostic"])


def verify(events, exit_code, captures):
    require(exit_code == 0, "terraform_exit")
    expected_runs = set(POSITIVE) | set(NEGATIVE)
    terminals, file_status = fixed_stream(events, NATIVE_FILE, expected_runs, plan_allowed=True)
    require(file_status == "pass" and all(status == "pass" for status in terminals.values()), "run_terminals")
    require_summary(events, {"status": "pass", "passed": len(expected_runs), "failed": 0, "errored": 0, "skipped": 0})
    plans = {}
    native_error_runs = set()
    for event in events:
        if event["type"] == "test_plan":
            run = event["@testrun"]
            require(run not in plans and isinstance(event.get("test_plan"), dict), "plan_count_or_shape:" + run)
            plans[run] = event["test_plan"]
        elif event["type"] == "diagnostic" and event["diagnostic"]["severity"] == "error":
            run = event.get("@testrun")
            require(event.get("@testfile") == NATIVE_FILE and isinstance(run, str) and run in NEGATIVE,
                    "unexpected_error_diagnostic")
            require_failure_diagnostic(run, event["diagnostic"])
            native_error_runs.add(run)
    # In -verbose, v1.17.0 displays original diagnostics AND a plan for runs
    # whose expected validation error was consumed for the status decision.
    require(set(plans) == expected_runs, "plan_run_set")
    require(native_error_runs == set(NEGATIVE), "native_diagnostic_run_set")
    for run in NEGATIVE:
        # Failed plans are not usable plans and need not have an empty partial
        # renderer structure. No fixture may show managed actions outside scope.
        plan = plans[run]
        changes = plan.get("resource_changes")
        require(changes is None or isinstance(changes, list), "negative_change_shape:" + run)
        seen = set()
        for change in changes or []:
            require(isinstance(change, dict), "negative_change_shape:" + run)
            address = change.get("address")
            require(isinstance(address, str) and address.startswith(PREFIX)
                    and address[len(PREFIX):] in RESOURCES and address not in seen
                    and change.get("mode") == "managed"
                    and isinstance(change.get("change"), dict)
                    and change["change"].get("actions") in (["create"], ["no-op"]),
                    "negative_plan_scope:" + run)
            seen.add(address)
    for plan in plans.values():
        require(all(plan.get(key) in (None, []) for key in ("resource_drift", "action_invocations", "deferred_changes")),
                "out_of_contract_plan_activity")
    for run, expected in POSITIVE.items():
        plan = copy.deepcopy(plans[run])
        for change in plan.get("resource_changes") or []:
            require(change.get("address", "").startswith(PREFIX), "resource_outside_module:" + run)
            change["address"] = change["address"][len(PREFIX):]
        check_plan(run, plan, expected)
        outputs = plan.get("output_changes") or {}
        require(outputs.get("backend_settings", {}).get("after") == BACKEND_SETTINGS, "backend_settings:" + run)
        require(outputs.get("bucket_name", {}).get("after") == BUCKET, "bucket_output:" + run)
    require(set(captures) == set(NEGATIVE) | set(MISSING), "oracle_set")
    for run, payload in captures.items():
        require_capture(run, payload)
    return {"status": "passed", "evidence_type": "actual_mock_plan_verification", "source": "offline_mock_events",
            "native_tests": len(expected_runs), "native_verbose_plans": len(plans), "positive_plans": len(POSITIVE),
            "negative_cases": len(NEGATIVE), "independent_negative_captures": len(captures),
            "required_input_rejections": len(MISSING)}


def plan_change(events, run, address):
    for event in events:
        if event.get("type") == "test_plan" and event.get("@testrun") == run:
            for item in event["test_plan"]["resource_changes"]:
                if item["address"] == PREFIX + address:
                    return item
    raise KeyError(address)


def output(events, run, name):
    return next(e for e in events if e.get("type") == "test_plan" and e.get("@testrun") == run)["test_plan"]["output_changes"][name]


def mutations():
    run = "bootstrap_state_bucket"
    yield "semantic", "state_key", lambda e: output(e, run, "backend_settings")["after"]["keys"].update(network="test/dev/network.tfstate")
    yield "semantic", "lockfile_off", lambda e: output(e, run, "backend_settings")["after"].update(use_lockfile=False)
    yield "semantic", "unencrypted_backend", lambda e: output(e, run, "backend_settings")["after"].update(encrypt=False)
    yield "semantic", "other_region", lambda e: output(e, run, "backend_settings")["after"].update(region="us-east-1")
    yield "semantic", "bucket_name", lambda e: plan_change(e, run, "aws_s3_bucket.this")["change"]["after"].update(bucket="test-s3-tfstate")
    yield "semantic", "caller_tags_lost", lambda e: plan_change(e, "caller_tags_pass_through", "aws_s3_bucket.this")["change"]["after"]["tags"].pop("owner")
    yield "semantic", "versioning_suspended", lambda e: plan_change(e, run, "aws_s3_bucket_versioning.this")["change"]["after"][
        "versioning_configuration"][0].update(status="Suspended")
    yield "semantic", "force_destroy", lambda e: plan_change(e, run, "aws_s3_bucket.this")["change"]["after"].update(force_destroy=True)
    yield "capture", "resource_outside_module", lambda e: plan_change(e, run, "aws_s3_bucket.this").update(address="aws_s3_bucket.this")
    yield "capture", "no_summary", lambda e: e.__setitem__(slice(None), [x for x in e if x.get("type") != "test_summary"])
    yield "capture", "no_plans", lambda e: e.__setitem__(slice(None), [x for x in e if x.get("type") != "test_plan"])
    source_plan = lambda e: next(x for x in e if x["type"] == "test_plan" and x["@testrun"] == run)
    yield "capture", "unknown_plan_run", lambda e: e.append({**source_plan(e), "@testrun": "not_a_run"})
    yield "capture", "duplicate_plan", lambda e: e.append(copy.deepcopy(source_plan(e)))
    yield "capture", "foreign_plan_file", lambda e: source_plan(e).update({"@testfile": "unexpected.tftest.hcl"})
    yield "capture", "state_event", lambda e: e.append({**source_plan(e), "type": "test_state"})
    yield "capture", "foreign_abstract_file", lambda e: next(x for x in e if x["type"] == "test_abstract")["test_abstract"].update(
        {"unexpected.tftest.hcl": [run]})
    yield "capture", "duplicate_abstract_run", lambda e: next(x for x in e if x["type"] == "test_abstract")["test_abstract"][NATIVE_FILE].append(run)
    yield "capture", "foreign_terminal_file", lambda e: next(
        x for x in e if x["type"] == "test_run" and x["test_run"]["run"] == run and "status" in x["test_run"]
    )["test_run"].update(path="unexpected.tftest.hcl")
    yield "capture", "unsupported_event", lambda e: e.append({"type": "apply_start"})
    yield "capture", "missing_native_expected_error", lambda e: e.__setitem__(slice(None), [
        x for x in e if not (x["type"] == "diagnostic" and x.get("@testrun") == "rejects_invalid_account"
                             and x["diagnostic"]["severity"] == "error")
    ])


def self_test(events, captures):
    counts = {"semantic_mutations": 0, "capture_failure_injections": 0}
    for kind, name, mutate in mutations():
        mutated = copy.deepcopy(events)
        mutate(mutated)
        try:
            verify(mutated, 0, captures)
        except (ValueError, KeyError, TypeError, StopIteration):
            counts["semantic_mutations" if kind == "semantic" else "capture_failure_injections"] += 1
            continue
        raise ValueError("mutation_not_detected:" + name)
    for name in ("negative_diagnostic_lost", "oracle_foreign_diagnostic", "oracle_unexpected_plan"):
        mutated = copy.deepcopy(captures)
        run = "rejects_invalid_account"
        rc, raw = mutated[run]
        if name == "negative_diagnostic_lost":
            raw = [e for e in raw if e["type"] != "diagnostic"]
        elif name == "oracle_foreign_diagnostic":
            next(e for e in raw if e["type"] == "diagnostic" and e["diagnostic"]["severity"] == "error")["@testfile"] = NATIVE_FILE
        else:
            raw.append({"type": "test_plan", "@testfile": f"oracle/{run}/rejection.tftest.hcl",
                        "@testrun": run, "test_plan": {}})
        mutated[run] = (rc, raw)
        try:
            verify(events, 0, mutated)
        except (ValueError, KeyError, TypeError, StopIteration):
            counts["capture_failure_injections"] += 1
        else:
            raise ValueError("mutation_not_detected:" + name)
    return counts


def unique_fields(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, "duplicate_json_field:" + key)
        result[key] = value
    return result


def load_events(handle):
    return [json.loads(line, object_pairs_hook=unique_fields) for line in handle if line.strip()]


def capture(terraform):
    """Run every rejected or missing input alone. The fixture header is the native fixture's own mock header."""
    header = (ROOT / NATIVE_FILE).read_text(encoding="utf-8").split("\nvariables {\n", 1)[0]
    require('mock_provider "aws" {}' in header and not re.search(r'^(?:run|variables)\b', header, re.M), "oracle_header")
    environment = {key: value for key, value in os.environ.items()
                   if not key.startswith(("AWS_", "TF_VAR_", "TF_CLI_ARGS"))}
    environment.update(TF_INPUT="0", TF_IN_AUTOMATION="1", AWS_EC2_METADATA_DISABLED="true",
                       AWS_SHARED_CREDENTIALS_FILE="/dev/null", AWS_CONFIG_FILE="/dev/null")
    captures = {}
    with tfvars_free_copy(ROOT) as (workspace, isolation):
        environment.update(isolation)
        for run in sorted(set(NEGATIVE) | set(MISSING)):
            supplied = {**INPUTS, **REJECTED.get(run, {})}
            supplied.pop(MISSING.get(run), None)
            folder = workspace / "oracle" / run
            folder.mkdir(parents=True)
            variables = "\n".join(f"  {name} = {json.dumps(value)}" for name, value in supplied.items())
            (folder / "rejection.tftest.hcl").write_text(
                header + "\nvariables {\n" + variables + '\n}\n\nrun "' + run + '" {\n  command = plan\n}\n', encoding="utf-8")
            process = subprocess.run([terraform, "test", "-json", "-no-color", "-verbose", "-test-directory=oracle/" + run,
                                      "-filter=oracle/" + run + "/rejection.tftest.hcl"], cwd=workspace, env=environment,
                                     capture_output=True, text=True, check=False, timeout=120)
            require(not process.stderr.strip(), "oracle_stderr:" + run)
            captures[run] = (process.returncode, load_events(process.stdout.splitlines()))
    return captures


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--test-events", required=True)
    parser.add_argument("--terraform-exit-code", type=int, required=True)
    parser.add_argument("--terraform", default="terraform")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    try:
        with open(args.test_events, encoding="utf-8") as handle:
            events = load_events(handle)
        captures = capture(args.terraform)
        report = verify(events, args.terraform_exit_code, captures)
        if args.self_test:
            report.update(self_test(events, captures))
    except (ValueError, KeyError, TypeError, OSError, StopIteration, subprocess.SubprocessError) as error:
        print("prod tfstate verification failed: " + str(error), file=sys.stderr)
        return 1
    print(json.dumps(report, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
