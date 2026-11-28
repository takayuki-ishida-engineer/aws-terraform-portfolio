#!/usr/bin/env python3
"""Bind existing AWS reference downloads to the bytes used by CI consumers.

No network operations: the workflow retains its existing five HTTPS downloads.
Receipts are job-local, exclusive, and tied to the current workflow attempt.
"""
import argparse
import hashlib
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

SOURCES = {
    "reference": ("ec2", "sso", "secretsmanager"),
    "lambda_workload": ("logs", "kms"),
}
CONSUMERS = {
    "reference": SOURCES["reference"],
    "lambda_workload": ("secretsmanager", *SOURCES["lambda_workload"]),
}
IDENTITY = ("GITHUB_REPOSITORY", "GITHUB_RUN_ID", "GITHUB_RUN_ATTEMPT",
            "GITHUB_JOB", "GITHUB_SHA", "GITHUB_WORKFLOW_REF")


class EvidenceError(ValueError):
    pass


def require(condition, message):
    if not condition:
        raise EvidenceError(message)


def identity(env):
    result = {key: env.get(key) for key in IDENTITY}
    require(all(isinstance(value, str) and value for value in result.values()), "missing_run_identity")
    require(all(result[key].isdigit() and int(result[key]) > 0
                for key in ("GITHUB_RUN_ID", "GITHUB_RUN_ATTEMPT")), "invalid_run_identity")
    return result


def target(root, service):
    return root / (service + "-authorization.json")


def receipt_path(root, service):
    return root / "ci-int-reference-receipts" / (service + ".json")


def measure(root, service):
    path = target(root, service)
    require(path.is_file() and not path.is_symlink(), "missing_or_unsafe_reference:" + service)
    data = path.read_bytes()
    require(bool(data), "empty_reference:" + service)
    return {"target": str(path), "size_bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def capture(root, step, service, env):
    require(service in SOURCES.get(step, ()), "unknown_reference_source")
    run = identity(env)
    record = {"schema": 1, "producer_step": step, "service": service,
              "uri": "https://servicereference.us-east-1.amazonaws.com/v1/" + service + "/" + service + ".json",
              "acquired_at_utc": datetime.now(timezone.utc).isoformat(), "identity": run,
              **measure(root, service)}
    path = receipt_path(root, service)
    path.parent.mkdir(mode=0o700, exist_ok=True)
    require(not path.parent.is_symlink(), "unsafe_receipt_directory")
    with path.open("x", encoding="utf-8") as output:
        json.dump(record, output, sort_keys=True)
        output.write("\n")
    return record


def verify(root, step, env):
    require(step in CONSUMERS, "unknown_reference_consumer")
    run = identity(env)
    receipts = []
    for service in CONSUMERS[step]:
        path = receipt_path(root, service)
        require(path.is_file() and not path.is_symlink(), "missing_or_unsafe_receipt:" + service)
        record = json.loads(path.read_text(encoding="utf-8"))
        producer = next(name for name, services in SOURCES.items() if service in services)
        require(isinstance(record, dict) and set(record) == {"schema", "producer_step", "service", "uri", "acquired_at_utc", "identity", "target", "size_bytes", "sha256"}, "invalid_receipt_schema:" + service)
        require(record["schema"] == 1 and record["producer_step"] == producer and record["service"] == service
                and record["identity"] == run and record["uri"] == "https://servicereference.us-east-1.amazonaws.com/v1/" + service + "/" + service + ".json", "wrong_receipt_identity:" + service)
        acquired = datetime.fromisoformat(record["acquired_at_utc"])
        require(acquired.tzinfo is not None and acquired.utcoffset() == timezone.utc.utcoffset(acquired)
                and acquired <= datetime.now(timezone.utc), "invalid_acquisition_time:" + service)
        require(all(record[key] == value for key, value in measure(root, service).items()), "reference_bytes_changed:" + service)
        receipts.append(record)
    return receipts


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("capture", "verify", "finish"))
    parser.add_argument("step", choices=tuple(SOURCES))
    parser.add_argument("--service")
    parser.add_argument("--status", type=int)
    args = parser.parse_args(argv)
    try:
        root = Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
        if args.command == "capture":
            require(args.service is not None and args.status is None, "capture_arguments")
            record = capture(root, args.step, args.service, os.environ)
            print("CI_EXTERNAL_REFERENCE_CAPTURE=" + json.dumps(record, sort_keys=True))
        elif args.command == "verify":
            require(args.service is None and args.status is None, "verify_arguments")
            verify(root, args.step, os.environ)
        else:
            require(args.service is None and args.status is not None and 0 <= args.status <= 255, "finish_arguments")
            receipts = []
            error = None
            try:
                receipts = verify(root, args.step, os.environ)
            except (OSError, ValueError, TypeError, KeyError) as exc:
                error = str(exc)
            result = {"schema": 1, "identity": identity(os.environ), "consumer_step": args.step,
                      "step_exit_code": args.status, "outcome": "success" if args.status == 0 and error is None else "failure",
                      "references": receipts, "error": error}
            print("CI_EXTERNAL_REFERENCE_EVIDENCE=" + json.dumps(result, sort_keys=True))
            return 0 if result["outcome"] == "success" else 1
    except (OSError, ValueError, TypeError, KeyError) as exc:
        print("External reference evidence refused: " + str(exc), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())


# CI-5/6/7: independent readback consumers. Inputs to these functions must come
# from the trusted GitHub/Git Objects/approval adapter, never the proposed report.
import re

_SHA40 = re.compile(r"[0-9a-f]{40}")


def compare_closure(approved, observed):
    """Compare an independently enumerated finite closure; unknowns never pass."""
    classes = {"executables", "actions", "downloads", "imports", "locks", "repository_paths"}
    require(isinstance(approved, dict) and isinstance(observed, dict)
            and set(approved) == classes | {"unknown"} and set(observed) == classes | {"unknown"}, "closure_schema")
    require(approved["unknown"] == observed["unknown"] == [], "unknown_closure")
    for category in sorted(classes):
        old, new = approved[category], observed[category]
        require(isinstance(old, list) and isinstance(new, list)
                and all(isinstance(x, str) and x for x in old + new)
                and len(old) == len(set(old)) and len(new) == len(set(new)), "closure_inventory:" + category)
        require(set(old) == set(new), "closure_delta_requires_qualification:" + category)
    return True


def security_reassessment(core, observed, checked_at, valid_until):
    """Check exact immutable scope and bounded freshness, not advisory absence."""
    fields = {"closure_sha256", "finding_index_sha256", "m1_m2_sha256", "dispositions"}
    require(isinstance(observed, dict) and set(observed) == fields | {"trigger_events"}, "security_readback_schema")
    expected = {"closure_sha256": core["closure_zip_sha256"],
                "finding_index_sha256": core["finding_index_sha256"],
                "m1_m2_sha256": core["m1_m2_zip_sha256"], "dispositions": core["dispositions"]}
    require(all(observed[key] == value for key, value in expected.items()), "security_scope_changed")
    require(sum(expected["dispositions"].values()) == 88 and expected["dispositions"]["UNDER_INVESTIGATION"] == 0,
            "security_dispositions_incomplete")
    require(isinstance(checked_at, datetime) and isinstance(valid_until, datetime)
            and checked_at.tzinfo is not None and valid_until.tzinfo is not None
            and checked_at <= datetime.now(timezone.utc) <= valid_until, "security_readback_stale")
    events = observed["trigger_events"]
    require(isinstance(events, list) and all(isinstance(event, str) for event in events), "security_trigger_schema")
    require(not events, "security_reevaluation_required:" + ",".join(events))
    return True


def verify_exact_readback(expected, readback):
    """Refuse mismatched PR/run/job/check records supplied by an independent reader.

    This is a pure validator, not an authenticated API client. The reviewer must
    acquire records from GitHub and Git Objects and pin the expected tuple.
    """
    keys = {"repository", "pr", "branch", "head", "base", "tested_commit", "tree",
            "run", "attempt", "workflow", "check", "app", "actor", "event"}
    require(isinstance(expected, dict) and set(expected) == keys, "expected_identity_schema")
    require(isinstance(readback, dict) and set(readback) == keys | {"state", "status", "conclusion",
            "parents", "threads", "active_runs", "check_conclusion", "check_head", "mode", "offline_contracts"}, "readback_schema")
    require(all(readback[key] == expected[key] for key in keys), "run_identity_mismatch")
    require(expected["app"] == 15368 and expected["event"] in ("pull_request", "workflow_dispatch"), "untrusted_app_or_event")
    require(all(isinstance(expected[key], str) and _SHA40.fullmatch(expected[key]) is not None
                for key in ("head", "base", "tested_commit", "tree")), "invalid_commit_identity")
    require(all(type(expected[key]) is int and expected[key] > 0 for key in ("pr", "run", "attempt")), "invalid_numeric_identity")
    require(readback["state"] == "open" and readback["status"] == "completed" and
            readback["conclusion"] == readback["check_conclusion"] == "success", "run_not_successful")
    require(readback["check_head"] in (expected["head"], expected["tested_commit"]), "check_head_mismatch")
    if expected["event"] == "pull_request":
        require(readback["parents"] == [expected["base"], expected["head"]], "merge_parent_mismatch")
    else:
        require(expected["tested_commit"] == expected["head"], "dispatch_commit_mismatch")
    require(readback["threads"] == [] and readback["active_runs"] == [], "unresolved_review_or_active_queue")
    require(readback["mode"] == "FULL" and readback["offline_contracts"] == "success", "required_evidence_missing")
    return True


def verify_postmerge_readback(expected_base, expected_tree, squash):
    require(isinstance(squash, dict) and set(squash) == {"parents", "tree"}, "squash_readback_schema")
    require(squash["parents"] == [expected_base] and squash["tree"] == expected_tree,
            "postmerge_parent_or_tree_mismatch")
    return True
