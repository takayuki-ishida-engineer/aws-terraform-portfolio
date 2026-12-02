"""Local proof of the proposed protected-main Exact Manifest and Full+Offline route.

Uses the existing premerge readback validator through a read-only API adapter.
This module does not post a status, run checks, or enable a hosted workflow.
"""
from dataclasses import asdict
from datetime import timedelta
import hashlib
import json
import re
import subprocess

from draft_trusted_manifest import FUS, identity, require, safe_path, verify_manifest
from integration_catalog import strict_json
from integration_premerge import EVENTS, exact_diff, latest_ci_run, tree_readback

SAFETY = ".github/workflows/pr-safety-ci.yml"
OFFLINE = ".github/workflows/aws-emulator-contracts.yml"
SHARDS = ("PR Safety plan", "PR Safety contracts", "PR Safety Terraform")
MAX_CHANGED_FILES = 300


def objects(repo, base, head):
    """Read a complete byte-level delta of two Git trees with renames disabled."""
    def git(*args):
        return subprocess.run(["git", "--no-replace-objects", "-C", str(repo), *args],
                              check=True, capture_output=True).stdout

    require(all(re.fullmatch(r"[a-f0-9]{40}", item) for item in (base, head)), "object-id")
    tree = git("rev-parse", "--verify", head + "^{tree}").decode().strip()
    require(git("merge-base", base, head).decode().strip() == base, "base-not-ancestor")
    changed = git("diff", "--name-status", "-z", "--no-renames", base, head, "--").split(b"\0")
    require(changed.pop() == b"" and len(changed) % 2 == 0, "raw-diff-shape")
    require(0 < len(changed) // 2 <= MAX_CHANGED_FILES, "incomplete-diff")
    # A worktree is not the evidence source. Inspect Git tree modes and blob bytes.
    result = {}
    for action, raw_path in zip(changed[::2], changed[1::2]):
        path = raw_path.decode("utf-8")
        require(action in (b"A", b"M") and safe_path(path) and path not in result, "unsafe-delta")
        row = git("--literal-pathspecs", "ls-tree", "-z", head, "--", path)
        require(row.endswith(b"\0") and row.count(b"\0") == 1, "unexpected-tree-entry")
        meta, actual_path = row[:-1].split(b"\t", 1)
        mode, kind, oid = meta.decode("ascii").split()
        require(kind == "blob" and actual_path == raw_path, "not-exact-blob")
        blob = identity(git("cat-file", "blob", oid), mode)
        require(blob.oid == oid, "git-blob-integrity")
        result[path] = blob
    return tree, result


def bind_main_pull(api, event, base):
    number = event["number"]
    require(type(number) is int and number > 0 and event["action"] in EVENTS, "pull-event")
    branch = api.get("/branches/main")
    required = api.get("/branches/main/protection/required_status_checks")
    require(branch["protected"] is True and branch["commit"]["sha"] == base
            and required["strict"] is True
            and required["checks"] == [{"context": "PR Safety CI", "app_id": 15368}], "protected-base")
    pr = api.get(f"/pulls/{number}")
    require(pr["number"] == number and pr["state"] == "open", "pull-state")
    require(pr["base"]["ref"] == "main" and pr["base"]["sha"] == base, "pull-base")
    repo_id = event["repository"]["id"]
    require(all(pr[side]["repo"]["full_name"] == api.repo and pr[side]["repo"]["id"] == repo_id
                and all(pr[side][k] == event["pull_request"][side][k] for k in ("ref", "sha"))
                for side in ("base", "head")), "pull-subject")
    head, merge = pr["head"]["sha"], pr["merge_commit_sha"]
    require(all(isinstance(item, str) and re.fullmatch(r"[a-f0-9]{40}", item) for item in (head, merge)),
            "pull-objects")
    compare = api.get(f"/compare/{base}...{head}")
    require(compare["behind_by"] == 0 and compare["merge_base_commit"]["sha"] == base, "pull-ancestry")
    _, base_files = tree_readback(api, base)
    head_commit, head_files = tree_readback(api, head)
    merge_commit, merge_files = tree_readback(api, merge)
    tree = head_commit["tree"]["sha"]
    require([p["sha"] for p in merge_commit["parents"]] == [base, head]
            and merge_commit["tree"]["sha"] == tree and merge_files == head_files, "pull-test-tree")
    delta = exact_diff(base_files, head_files)
    require(pr["changed_files"] == delta["total"], "pull-diff-count")
    return ({"head": head, "base": base, "tree": tree, "branch": pr["head"]["ref"], "repo_id": repo_id}, delta)


def full_and_offline(api, pr):
    safety = latest_ci_run(api, pr, "PR Safety CI", SAFETY)
    shards = [latest_ci_run(api, pr, name, SAFETY) for name in SHARDS]
    offline = latest_ci_run(api, pr, "static-contracts", OFFLINE)
    fields = ("run", "attempt", "suite", "app", "workflow", "head", "current_base", "tree")
    require(all(all(row[k] == safety[k] for k in fields) for row in shards), "full-shard-origin")
    require(len({row["job"] for row in [safety, *shards]}) == 4, "full-shard-duplicate")
    require(offline["run"] != safety["run"] and all(offline[k] == safety[k] for k in
            ("app", "head", "current_base", "tree")), "offline-origin")
    return {"safety": safety, "full_shards": shards, "offline_contracts": offline}


def observe(*, api, event, repo, anchor_path, anchor, now):
    """Evaluate independently read Base/API receipts and reread to detect races.

    The trusted caller must establish the anchor, the reviewed validator bytes,
    and separate q3 registrations. Receipt production is observation only.
    """
    require(anchor["base_ref"] == "refs/heads/main" and safe_path(anchor_path)
            and anchor_path == anchor["path"], "anchor-path")
    require(anchor["retrieved_at"].tzinfo is not None and now.tzinfo is not None
            and timedelta(0) <= now - anchor["retrieved_at"] <= timedelta(minutes=30), "anchor-freshness")
    require(anchor["mode"] == "FULL" and anchor["repository"] == api.repo, "anchor-route")
    require(anchor["plan_origin"] == "INDEPENDENT_PROTECTED_MAIN_READBACK", "anchor-origin")
    base = anchor["base"]
    pr, delta = bind_main_pull(api, event, base)
    tree, blobs = objects(repo, base, pr["head"])
    require({row["path"]: (row["mode"], row["blob"]) for row in delta["entries"]}
            == {path: (blob.mode, blob.oid) for path, blob in blobs.items()}, "pull-delta-mismatch")
    require(pr["tree"] == tree, "api-tree-mismatch")
    record = subprocess.run(["git", "--no-replace-objects", "-C", str(repo), "show",
                             base + ":" + anchor_path], check=True, capture_output=True).stdout
    require(hashlib.sha256(record).hexdigest() == anchor["sha256"], "protected-plan-digest")
    plan = strict_json(record.decode())
    fields = {"schema", "mode", "valid_until", "fus", "qualification"}
    require(isinstance(plan, dict) and set(plan) == fields and type(plan["schema"]) is int
            and plan["schema"] == 1 and plan["mode"] == "FULL", "protected-plan-schema")
    require(isinstance(plan["qualification"], dict) and set(plan["qualification"]) == FUS,
            "protected-qualification-set")
    for fu, item in plan["qualification"].items():
        require(isinstance(item, dict) and set(item) == {"registration", "gate_status", "record_sha256"}
                and item["registration"] == "REGISTERED_EXACT"
                and item["gate_status"] == "CLOSED_FOR_SCOPE" and isinstance(item["record_sha256"], str)
                and re.fullmatch(r"[a-f0-9]{64}", item["record_sha256"]), "unqualified-fu:" + fu)
    # A committed record cannot contain the SHA of its own commit. Bind exact
    # dynamic identities through the independent readback anchor.
    bound = json.dumps({"base": base, "head": anchor["head"], "tree": anchor["tree"],
                        "valid_until": plan["valid_until"], "fus": plan["fus"]}).encode()
    binding = verify_manifest(base_ref=anchor["base_ref"], base_sha=pr["base"],
                              expected_base=base, pinned_record_sha256=hashlib.sha256(bound).hexdigest(),
                              protected_record_bytes=bound, candidate_identities=blobs,
                              expected_head_sha=anchor["head"], candidate_head_sha=pr["head"],
                              expected_tree=anchor["tree"], observed_tree=tree, now=now)
    runs = full_and_offline(api, pr)
    require(all(row["tree"] == tree for row in (runs["safety"], runs["offline_contracts"])), "receipt-tree")
    require((pr, delta) == bind_main_pull(api, event, base)
            and runs == full_and_offline(api, pr), "subject-changed")
    return {"status": "DRAFT_READBACK", "binding": binding, "readback": runs,
            "blobs": {path: asdict(blob) for path, blob in blobs.items()}}
