"""Offline large-change qualification. The adopted 300-path guard stays intact."""
from collections.abc import Mapping
from hashlib import sha1, sha256
from importlib import util
from pathlib import Path
import re
import subprocess

from draft_trusted_manifest import require, safe_path
from impact import matches

OID = re.compile(r"[a-f0-9]{40}")
MODES = {"100644": "blob", "100755": "blob", "120000": "blob", "160000": "commit", "040000": "tree"}
W6_FILE = ".github/workflows/aws-emulator-rehearsal.yml"
MAX_ENTRIES = 100_000
GITHUB_PATH_WINDOW = 300


def git(repo, *args):
    return subprocess.run(["git", "--no-replace-objects", "-C", str(repo), *args],
                          check=True, capture_output=True).stdout


def local_tree(repo, root):
    """Complete inventory without compare API, changed-files caps or worktree input."""
    require(OID.fullmatch(root) is not None, "tree-id")
    raw = git(repo, "ls-tree", "-rz", root)
    rows = {}
    for row in raw.split(b"\0")[:-1]:
        meta, pathname = row.split(b"\t", 1)
        mode, kind, oid = meta.decode("ascii").split()
        path = pathname.decode("utf-8")
        require(safe_path(path) and path not in rows, "local-tree-path")
        require(kind != "tree" and MODES.get(mode) == kind and OID.fullmatch(oid), "local-tree-identity")
        rows[path] = (mode, kind, oid)
    require(not raw or raw.endswith(b"\0"), "local-tree-truncated")
    return rows


def tree_oid(entries):
    """Reconstruct the Git Merkle identity of one non-recursive tree response."""
    parts = []
    names = set()
    for row in entries:
        path, mode, kind, oid = (row.get(key) for key in ("path", "mode", "type", "sha"))
        require(safe_path(path) and "/" not in path and path not in names, "directory-tree-path")
        require(MODES.get(mode) == kind and kind in MODES.values()
                and isinstance(oid, str) and OID.fullmatch(oid), "directory-tree-identity")
        names.add(path)
        name = path.encode("utf-8")
        sort_key = name + (b"/" if kind == "tree" else b"")
        value = mode.lstrip("0").encode("ascii") + b" " + name + b"\0" + bytes.fromhex(oid)
        parts.append((sort_key, value))
    body = b"".join(value for _, value in sorted(parts))
    return sha1(f"tree {len(body)}\0".encode("ascii") + body).hexdigest()


def independent_tree(get_tree, root):
    """Walk direct tree records and prove every directory by its object hash."""
    pending = [("", root, 0)]
    rows = {}
    entries_seen = 0
    while pending:
        prefix, oid, depth = pending.pop()
        require(OID.fullmatch(oid) and depth <= 64, "directory-tree-boundary")
        page = get_tree(oid)
        require(isinstance(page, Mapping) and page.get("sha") == oid and page.get("truncated") is False
                and isinstance(page.get("tree"), list), "directory-tree-truncated")
        entries = page["tree"]
        require(all(isinstance(row, Mapping) for row in entries), "directory-tree-shape")
        entries_seen += len(entries)
        require(entries_seen <= MAX_ENTRIES and tree_oid(entries) == oid, "directory-tree-hash-or-bound")
        for row in entries:
            path = prefix + row["path"]
            if row["type"] == "tree":
                pending.append((path + "/", row["sha"], depth + 1))
            else:
                require(path not in rows, "duplicate-tree-path")
                rows[path] = (row["mode"], row["type"], row["sha"])
    return rows


def qualify_delta(repo, base, head, get_tree, expected, *, writers):
    """Compare two complete trees and a separately supplied exact Writer inventory."""
    require(all(OID.fullmatch(item) for item in (base, head)), "commit-id")
    require(git(repo, "merge-base", base, head).decode().strip() == base, "base-ancestry")
    base_tree, head_tree = [git(repo, "rev-parse", item + "^{tree}").decode().strip() for item in (base, head)]
    before, after = [local_tree(repo, root) for root in (base_tree, head_tree)]
    require(before == independent_tree(get_tree, base_tree) and after == independent_tree(get_tree, head_tree),
            "independent-inventory-disagrees")
    changes = {path for path in before.keys() | after.keys() if before.get(path) != after.get(path)}
    require(bool(changes) and isinstance(expected, dict) and set(expected) == changes, "manifest-completeness")
    require(isinstance(writers, dict) and set(writers) == changes, "writer-inventory-completeness")
    for path in sorted(changes):
        row = expected[path]
        require(isinstance(row, dict) and set(row) == {"status", "mode", "blob", "sha256", "writer"}
                and isinstance(row["writer"], str) and re.fullmatch(r"[A-Z0-9/-]+", row["writer"]), "writer-manifest-shape")
        require(row["writer"] == writers[path], "manifest-writer-mismatch")
        require(path in after and after[path][0:2] == ("100644", "blob")
                and (path not in before or before[path][0:2] == after[path][0:2]), "delete-or-mode-needs-qualification")
        mode, _, oid = after[path]
        raw = git(repo, "cat-file", "blob", oid)
        require((row["status"], row["mode"], row["blob"], row["sha256"])
                == ("M" if path in before else "A", mode, oid, sha256(raw).hexdigest()), "manifest-object-mismatch")
    return {"status": "OFFLINE_INVENTORY", "base": base, "head": head, "base_tree": base_tree,
            "head_tree": head_tree, "path_count": len(changes), "changed_paths": sorted(changes)}


def full_coverage(steps, expected_counts, actual, *, head, tree, baseline_steps, baseline_counts):
    """Reject a partial FULL receipt. Expectations are independent and pre-fixed."""
    require(isinstance(steps, (tuple, list)) and len(steps) == len(set(steps)) >= 42, "step-floor")
    require(isinstance(expected_counts, dict) and len(expected_counts) >= 38, "suite-floor")
    require(all(isinstance(counters, dict) and counters and
                all(type(count) is int and count >= 0 for count in counters.values())
                for counters in expected_counts.values()), "expected-counts-shape")
    require(sum(map(len, expected_counts.values())) >= 154, "counter-floor")
    require(isinstance(baseline_steps, (tuple, list)) and len(set(baseline_steps)) >= 42
            and isinstance(baseline_counts, dict) and len(baseline_counts) >= 38
            and all(isinstance(counters, dict) and counters
                    and all(type(count) is int and count >= 0 for count in counters.values())
                    for counters in baseline_counts.values())
            and sum(map(len, baseline_counts.values())) >= 154, "missing-baseline-expectations")
    require(set(baseline_steps) <= set(steps)
            and all(suite in expected_counts
                    and all(key in expected_counts[suite] and expected_counts[suite][key] >= count
                            for key, count in counters.items())
                    for suite, counters in baseline_counts.items()), "baseline-step-or-count-reduction")
    require(OID.fullmatch(head) and OID.fullmatch(tree) and actual.get("head") == head and actual.get("tree") == tree,
            "test-subject")
    require(type(actual.get("attempt")) is int and actual["attempt"] > 0 and
            actual.get("mode") == "FULL" and actual.get("app_id") == 15368, "test-route")
    require(actual.get("steps") == dict.fromkeys(steps, "success"), "incomplete-full-steps")
    measured = actual.get("counts")
    require(isinstance(measured, dict) and measured == expected_counts and
            all(type(count) is int for counters in measured.values() for count in counters.values()),
            "incomplete-full-counts")
    return "OBSERVED_FULL_COVERAGE"


W6_NEED = ("feature_complete", "material_impact", "scheduled_full_check")


def w6_path_plan(paths, workflow_triggers, *, result_head, result_tree, historical=False, assessment=None):
    """Record whether one merge needs a rehearsal. The Owner's dispatch is its only start.

    ``historical`` replays the path rule that applied to receipts of automatic runs.
    """
    require(OID.fullmatch(result_head) and OID.fullmatch(result_tree), "w6-subject")
    require(isinstance(paths, list) and paths and all(safe_path(p) for p in paths), "w6-inventory")
    require(len(paths) == len(set(paths)), "w6-duplicate-path")
    if not historical:
        require(set(workflow_triggers) == {"workflow_dispatch"}, "w6-manual-trigger")
        require(type(assessment) is dict and set(assessment) == {*W6_NEED, "reason"}
                and all(type(assessment[key]) is bool for key in W6_NEED)
                and type(assessment["reason"]) is str and assessment["reason"].strip(), "w6-assessment")
        required = any(assessment[key] for key in W6_NEED)
        return {"head": result_head, "tree": result_tree, "matches": [], "required": required,
                "manual": True, "assessment": dict(assessment),
                "disposition": "AUTHORIZE_OWNER_DISPATCH" if required else "NOT_APPLICABLE"}
    push = workflow_triggers["push"]
    require(push.get("branches") == ["main"] and set(push) == {"branches", "paths"}
            and "workflow_dispatch" in workflow_triggers, "w6-trigger-contract")
    patterns = push["paths"]
    require(isinstance(patterns, list) and bool(patterns) and
            all(isinstance(item, str) and re.fullmatch(r"[A-Za-z0-9._/-]+(?:\*\*)?", item) for item in patterns),
            "w6-trigger-pattern")
    matching = sorted(path for path in paths if matches(path, patterns))
    return {"head": result_head, "tree": result_tree, "matches": matching, "required": bool(matching),
            "disposition": "AWAIT_EXACT_RUN_OR_AUTHORIZE_OWNER_DISPATCH" if matching else "NOT_APPLICABLE"}


def w6_trigger_reservation(paths, workflow_triggers, *, result_head, result_tree, unchanged_workflow):
    """Prove matching within any ordering of the documented 300-path window.

    Historical: it applied while a push to main could start the rehearsal.
    This bounds only path-filter eligibility for the planned main transition.
    Event delivery and successful Owner-gated execution need actual readback.
    """
    require(unchanged_workflow is True, "w6-trigger-workflow-not-pinned")
    plan = w6_path_plan(paths, workflow_triggers, result_head=result_head, result_tree=result_tree, historical=True)
    sample_size = min(GITHUB_PATH_WINDOW, len(paths))
    nonmatching = len(paths) - len(plan["matches"])
    minimum = max(0, sample_size - nonmatching)
    if not plan["required"]:
        status = "NOT_APPLICABLE"
    elif minimum:
        status = "ORDER_INDEPENDENT_PATH_MATCH"
    else:
        status = "HOLD_REQUIRES_SCOPED_OWNER_DISPATCH_DECISION"
    return {**plan, "window_size": sample_size, "nonmatching": nonmatching,
            "minimum_matches_in_window": minimum, "path_filter_status": status,
            "execution_status": "AWAIT_EXACT_OWNER_RUN" if plan["required"] else "NOT_APPLICABLE"}


def w6_checkpoint(plan, observed, *, latest_attempt=None, readback_tree=None, dispatch_authorized=False):
    """Offline receipt gate. This never issues a dispatch or advances a merge."""
    if not plan["required"]:
        return "NOT_APPLICABLE"
    if observed is None:
        return "HOLD_W6_OWNER_DISPATCH_DECISION" if dispatch_authorized else "HOLD_W6_MISSING"
    run = observed["run"]
    tested = observed["tested"]
    require(type(run["id"]) is int and run["id"] > 0 and type(run["attempt"]) is int
            and run["attempt"] == latest_attempt == 1 and run["head_sha"] == tested.get("sha") == plan["head"]
            and readback_tree == plan["tree"], "w6-exact-attempt-tree")
    require((run["event"] == "push" and not plan.get("manual"))
            or (run["event"] == "workflow_dispatch" and dispatch_authorized), "w6-unauthorized-dispatch")
    require(observed["workflow"]["file"] == W6_FILE and run["head_branch"] == "main"
            and run["status"] == "completed" and run["conclusion"] == "success"
            and run["actor_is_repository_owner"] is True and run["triggering_actor_is_repository_owner"] is True,
            "w6-run")
    require(observed["result"] == {"overall": "PASS", "basis": "summary-record", "failure": None}
            and tested["scenario_id"] == "all", "w6-evidence")
    ledger_path = Path(__file__).resolve().parents[1] / "emulator-evidence" / "harvest.py"
    spec = util.spec_from_file_location("w6_evidence_ledger", ledger_path)
    ledger = util.module_from_spec(spec)
    spec.loader.exec_module(ledger)
    try:
        ledger.validate(observed)
    except (ledger.Invalid, ValueError, KeyError, TypeError):
        require(False, "w6-ledger-contract")
    return "OBSERVED_W6"
