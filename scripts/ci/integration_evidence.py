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


def security_reassessment(core, observed, checked_at, valid_until, *, now=None):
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
            and checked_at <= (datetime.now(timezone.utc) if now is None else now) <= valid_until, "security_readback_stale")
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


def git_tree(root, revision):
    """Read exact tracked mode/object/path tuples; no network or Git mutation."""
    import subprocess
    data = subprocess.run(["git", "ls-tree", "-r", "-z", "--full-tree", revision], cwd=root,
                          check=True, capture_output=True).stdout
    records = {}
    for entry in data.split(b"\0"):
        if not entry:
            continue
        meta, path = entry.split(b"\t", 1)
        mode, kind, digest = meta.decode("ascii").split()
        path = path.decode("utf-8")
        require(path not in records, "duplicate_tree_path")
        records[path] = (mode, kind, digest)
    return records


def closure_source_refs(root, paths):
    """Bounded lexical inventory in changed Python sources. Exact blob pins
    also bind all import/subprocess arguments and indirect source edges."""
    import ast
    imports, processes = [], []
    for path in sorted(paths):
        if not path.endswith(".py"):
            continue
        text = (root / path).read_text(encoding="utf-8")
        ast.parse(text, filename=path)
        for number, line in enumerate(text.splitlines(), 1):
            line = line.strip()
            if re.match(r"^(?:import |from [A-Za-z_.]+ import )", line):
                imports.append(f"{path}:{number}:{line}")
            if "subprocess." in line:
                processes.append(f"{path}:{number}:{line}")
    return sorted(imports), sorted(processes)


def lock_path(path):
    return path.endswith((".lock", ".lock.json", "-lock.json", ".lock.hcl",
                          ".lock.yaml", "-lock.yaml", ".lock.yml", "-lock.yml",
                          ".lock.toml", ".lock.txt"))


def closure_path(path, scope):
    return (path in scope["baseline_paths"] or path in scope["delta_blobs"] or
            path.startswith((".github/", "scripts/ci/", "scripts/repository-hygiene/")) or
            lock_path(path))


def scoped_changes(base, head, scope):
    return {path for path in set(base) | set(head)
            if base.get(path) != head.get(path) and closure_path(path, scope)}


def comparison_base(root):
    """Resolve the current PR base separately from the immutable CORE baseline."""
    import subprocess

    def git(*args):
        return subprocess.run(["git", *args], cwd=root, check=True, capture_output=True,
                              text=True).stdout.strip()

    event = os.environ.get("GITHUB_EVENT_NAME")
    head = git("rev-parse", "HEAD")
    if event == "pull_request":
        payload = json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_text(encoding="utf-8"))
        pull = payload["pull_request"]
        parents = git("rev-list", "--parents", "-n", "1", "HEAD").split()
        require(len(parents) == 3 and parents[0] == head == os.environ.get("GITHUB_SHA") and
                parents[2] == pull["head"]["sha"] and parents[1] == pull["base"]["sha"] and
                pull["base"]["ref"] in ("main", "integration/proof-01", "integration/step3", "integration/step3-v3", "integration/step3-v4"), "closure_pr_base_mismatch")
        if pull["base"]["ref"] != "main":
            require(pull["base"]["repo"]["full_name"] == pull["head"]["repo"]["full_name"] == os.environ.get("GITHUB_REPOSITORY"), "closure_foreign_repository")
        return parents[1]
    if event == "workflow_dispatch":
        record = json.loads((Path(os.environ["RUNNER_TEMP"]) / "full-ci-trigger.json").read_text(encoding="utf-8"))
        require(record["event"] == event and record["run_sha"] == head == os.environ.get("GITHUB_SHA") and
                record["run_attempt"] == os.environ.get("GITHUB_RUN_ATTEMPT"),
                "closure_dispatch_identity")
        base = git("rev-parse", "refs/remotes/origin/main")
        require(record["base_main_sha"] == base, "closure_dispatch_base_mismatch")
    else:
        require(not event and os.environ.get("GITHUB_ACTIONS") != "true", "closure_event_not_allowed")
        base = git("rev-parse", "--verify", "refs/remotes/origin/main^{commit}")
    require(re.fullmatch(r"[0-9a-f]{40}", base) is not None, "closure_comparison_base_invalid")
    git("merge-base", "--is-ancestor", base, "HEAD")
    return base


def security_gate(core, observed, checked_at, valid_until, closure_changed, *, now=None):
    """Never treat expired evidence as current acceptance. Only an unchanged
    closure may run its ordinary checks with an explicit reassessment warning."""
    require(type(closure_changed) is bool, "closure_change_flag")
    require(isinstance(checked_at, datetime) and isinstance(valid_until, datetime) and
            checked_at.tzinfo is not None and valid_until.tzinfo is not None and
            checked_at <= valid_until, "security_readback_time_schema")
    now = datetime.now(timezone.utc) if now is None else now
    require(isinstance(now, datetime) and now.tzinfo is not None and checked_at <= now,
            "security_readback_time_schema")
    # Validate scope and known trigger events even when time alone is stale.
    security_reassessment(core, observed, checked_at, valid_until,
                          now=min(now, valid_until))
    if now > valid_until:
        require(not closure_changed, "security_readback_stale")
        return "SECURITY_REASSESSMENT_DUE"
    return "FIXED_RECORD_BOUND"


def approved_lock_reuse(root, baseline, head, scope, current_base):
    """Only an exact, prequalified Terraform lock in an exact reviewed integration manifest.
    No unknown checksum, deletion, changed existing provider or other lock type can pass.
    """
    from integration_premerge import ROOT_LOCK, qualified_lock_reuse, Refusal
    changed_locks = {path for path in set(baseline) | set(head)
                     if ROOT_LOCK.fullmatch(path) is not None and baseline.get(path) != head.get(path)}
    if not changed_locks or os.environ.get("GITHUB_EVENT_NAME") != "pull_request":
        return set()
    import subprocess
    pull = json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_text(encoding="utf-8"))["pull_request"]
    if pull["base"]["ref"] not in ("integration/proof-01", "integration/step3", "integration/step3-v3", "integration/step3-v4"):
        return set()
    raw = subprocess.run(["git", "show", current_base + ":scripts/ci/integration_contract.json"], cwd=root, check=True, capture_output=True).stdout
    from integration_catalog import strict_json
    trusted = strict_json(raw.decode("utf-8"))
    manifests = [row for row in trusted.get("integration_manifests", {}).values()
                 if row.get("base_ref") == pull["base"]["ref"] and row.get("head_ref") == pull["head"]["ref"] and row.get("one_shot") is True]
    if len(manifests) != 1:
        return set()
    blobs = trusted["core"]["closure"].get("qualified_terraform_lock_blobs", [])
    # Pin the accepted original lock inventory, not arbitrary provider/version text.
    original = {row[2] for path, row in baseline.items() if ROOT_LOCK.fullmatch(path) is not None}
    require(blobs and set(blobs) <= original, "lock_qualification_anchor")
    allowed = set()
    for path in sorted(changed_locks):
        old, new = baseline.get(path), head.get(path)
        if new is None or new[:2] != ("100644", "blob"):
            continue
        try:
            qualified_lock_reuse(path=path, old_blob=old[2] if old else None, new_blob=new[2], approved_lock_blobs=blobs, manifest_paths=manifests[0]["paths"])
        except Refusal:
            continue
        file = root / path
        require(file.is_file() and not file.is_symlink(), "unsafe_lock_path:" + path)
        raw = file.read_bytes()
        require(hashlib.sha1(("blob " + str(len(raw)) + "\0").encode() + raw).hexdigest() == new[2], "lock_worktree_mismatch:" + path)
        allowed.add(path)
    return allowed


def qualified_executables(pins):
    observed = []
    for path, pin in sorted(pins.items()):
        binary = Path(path)
        require(binary.is_file() and not binary.is_symlink(), "missing_qualified_executable:" + path)
        with binary.open("rb") as stream:
            actual = hashlib.file_digest(stream, "sha256").hexdigest()
        require(actual == pin, "unqualified_executable:" + path)
        observed.append(path + "=" + actual)
    return observed


def requalification_scope_sha256(scope, protected_base):
    """Digest the proposed registry and time window without hashing its own approval."""
    record = scope["security_record"]
    subject = {
        "protected_base": protected_base,
        "closure": {key: value for key, value in scope.items() if key != "security_record"},
        "checked_at": record["checked_at"],
        "valid_until": record["valid_until"],
    }
    return hashlib.sha256(json.dumps(subject, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def require_current_requalification(base_contract, candidate_contract, *, protected_base=None):
    """Check the independently reviewed scope; PR review establishes who issued it."""
    old = base_contract["core"]["closure"]
    new = candidate_contract["core"]["closure"]
    for field in ("closure_zip_sha256", "finding_index_sha256", "m1_m2_zip_sha256", "dispositions"):
        require(candidate_contract["core"][field] == base_contract["core"][field], "historical_security_scope_changed")
    if new == old:
        return
    before, after = old["security_record"], new["security_record"]
    approval = after.get("requalification")
    require(isinstance(approval, dict) and set(approval) == {"protected_base", "decision", "scope_sha256"},
            "closure_requalification_scope_missing")
    subject_base = approval["protected_base"]
    require(isinstance(subject_base, str) and re.fullmatch(r"[0-9a-f]{40}", subject_base)
            and (protected_base is None or subject_base == protected_base), "closure_requalification_base_mismatch")
    decision = approval["decision"]
    require(isinstance(decision, str) and re.fullmatch(r"OD-[A-Z0-9]+(?:-[A-Z0-9]+)*", decision)
            and decision == new["decision"] and decision != old["decision"], "closure_requalification_decision")
    require(approval["scope_sha256"] == requalification_scope_sha256(new, subject_base),
            "closure_requalification_scope_mismatch")
    require(all(isinstance(after.get(field), str) for field in ("checked_at", "valid_until")),
            "closure_requalification_requires_current_security")
    old_time = datetime.fromisoformat(before["checked_at"])
    new_time = datetime.fromisoformat(after["checked_at"])
    until = datetime.fromisoformat(after["valid_until"])
    require(old_time.tzinfo and new_time.tzinfo and new_time > old_time
            and until.tzinfo and new_time <= until and after["readback"] == before["readback"],
            "closure_requalification_requires_current_security")


def repository_closure(root, contract, *, tree_reader=git_tree, executable_pins=None,
                       current_base=None, now=None):
    """Compare the reviewed finite CORE snapshot and exact scoped delta.
    New source or lock changes require a target-specific requalification.
    The contract file itself is bound by the independent evidence Decision.
    This is a finite source closure, not a dynamic whole-program trace.
    """
    from integration_provenance import GPG_BINARY_PINS
    core = contract["core"]
    scope = core["closure"]
    require(core["closure_status"] == "SCOPED_QUALIFICATION_FIXED_PENDING_INDEPENDENT_REVIEW",
            "closure_decision_missing")
    require(re.fullmatch(r"[0-9a-f]{40}", scope["base"]), "closure_base_invalid")
    base, head = tree_reader(root, scope["base"]), tree_reader(root, "HEAD")
    approved = scope["delta_blobs"]
    contract_path = "scripts/ci/integration_contract.json"
    prior = scope["baseline_paths"]
    require(len(prior) == len(set(prior)) == 78 and all(path in base for path in prior), "core_baseline_inventory")
    baseline_text = "".join(path + "\t" + base[path][2] + "\n" for path in sorted(prior))
    require(hashlib.sha256(baseline_text.encode()).hexdigest() == scope["baseline_path_blob_sha256"],
            "core_baseline_digest")
    pr_base = comparison_base(root) if current_base is None else current_base
    require(re.fullmatch(r"[0-9a-f]{40}", pr_base) is not None, "closure_comparison_base_invalid")
    reuse = approved_lock_reuse(root, base, head, scope, pr_base)
    changed = scoped_changes(base, head, scope) - reuse
    # Ordinary FU resources and evidence are outside the approved CI-5
    # source boundary; their own Impact Map and test gates remain mandatory.
    unknown = sorted(changed - set(approved) - {contract_path})
    require(not unknown, "unqualified_repository_delta:" + ",".join(unknown))
    require(set(approved) | {contract_path} <= changed, "incomplete_reviewed_delta")
    expected_paths = {path: base[path][2] for path in prior}
    expected_paths.update(approved)
    for path, digest in expected_paths.items():
        require((path in approved and head.get(path) == ("100644", "blob", digest)) or
                (path not in approved and head.get(path) == base[path]), "closure_source_pin:" + path)
        target_path = root / path
        require(target_path.is_file() and not target_path.is_symlink(), "unsafe_closure_path:" + path)
        raw = target_path.read_bytes()
        require(hashlib.sha1(("blob " + str(len(raw)) + "\0").encode() + raw).hexdigest() == digest,
                "closure_worktree_mismatch:" + path)
    def locks(tree):
        return sorted(path + "=" + tree[path][2] for path in tree if lock_path(path))
    workflows = (".github/workflows/terraform-offline-ci.yml", ".github/workflows/pr-safety-ci.yml",
                 ".github/workflows/aws-emulator-contracts.yml", ".github/workflows/integration-premerge.yml",
                 ".github/workflows/integration-full-ci.yml")
    for path in workflows:
        require(path in head and (root / path).is_file(), "closure_workflow_missing:" + path)
    all_text = "\n".join((root / path).read_text(encoding="utf-8") for path in workflows)
    actions = sorted(set(re.findall(r"(?m)^\s*(?:-\s*)?uses:\s*([^\s#]+)", all_text)))
    downloads = sorted(set(re.findall(r"https://[A-Za-z0-9._/~%+?=&-]+", all_text)))
    imports, processes = closure_source_refs(root, approved)
    # Read exact qualified verifier bytes before any use, without executing them.
    pins = GPG_BINARY_PINS if executable_pins is None else executable_pins
    require(pins == GPG_BINARY_PINS, "verifier_inventory_changed")
    observed_tools = qualified_executables(pins)
    observed = {"executables": sorted(processes + observed_tools), "actions": actions,
                "downloads": downloads, "imports": imports, "locks": locks(head),
                "repository_paths": sorted(path + "=" + head[path][2] for path in expected_paths),
                "unknown": unknown}
    # A permanent requalification pins each added/changed lock explicitly in
    # delta_blobs. Retain the independently authorized one-shot reuse route.
    registered_locks = {path for path in approved if lock_path(path)}
    lock_expected = {**base, **{path: head[path] for path in reuse | registered_locks}}
    expected = {**scope["inventory"], "locks": locks(lock_expected),
                "repository_paths": sorted(path + "=" + digest for path, digest in expected_paths.items())}
    require(compare_closure(expected, observed), "closure_diff")
    risk = scope["security_record"]
    current_delta = scoped_changes(tree_reader(root, pr_base), head, scope) - reuse
    approval = risk.get("requalification")
    if current_delta and approval is not None:
        require(approval["protected_base"] == pr_base, "closure_requalification_base_mismatch")
    security_status = security_gate(core, risk["readback"], datetime.fromisoformat(risk["checked_at"]),
                                    datetime.fromisoformat(risk["valid_until"]), bool(current_delta), now=now)
    return {"status": "passed_finite_scope", "decision": scope["decision"], "base": scope["base"],
            "comparison_base": pr_base, "current_closure_changes": sorted(current_delta),
            "security_status": security_status,
            "qualified_gpg": observed_tools, "actions": actions, "downloads": downloads,
            "source_paths": len(expected_paths), "locks": len(locks(head)), "unknown": len(unknown),
            "security": "fixed record bound; advisory/KEV/fixed-release review remains an independent merge obligation",
            "contract_sha256": hashlib.sha256((root / contract_path).read_bytes()).hexdigest()}


def closure_main():
    from integration_catalog import strict_json
    root = Path(__file__).resolve().parents[2]
    try:
        contract = strict_json((root / "scripts/ci/integration_contract.json").read_text(encoding="utf-8"))
        import subprocess

        base_ref = comparison_base(root)
        approved = subprocess.check_output(
            ["git", "--no-replace-objects", "show", base_ref + ":scripts/ci/integration_contract.json"],
            cwd=root, text=True,
        )
        require_current_requalification(strict_json(approved), contract, protected_base=base_ref)
        result = repository_closure(root, contract, current_base=base_ref)
        print("CI_CLOSURE_DIFF=" + json.dumps(result, sort_keys=True))
        if result["security_status"] == "SECURITY_REASSESSMENT_DUE":
            notice = ("SECURITY_REASSESSMENT_DUE: unchanged qualified closure; "
                      "expired risk record is not renewed or accepted by this run. "
                      "Independent current security review remains required.")
            print(notice)
            summary = os.environ.get("GITHUB_STEP_SUMMARY")
            if summary:
                with open(summary, "a", encoding="utf-8") as output:
                    output.write("\n## Security reassessment\n\n" + notice + "\n")
        return 0
    except Exception as exc:
        print("CI closure refused: " + str(exc), file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(closure_main() if sys.argv[1:] == ["closure"] else main())
