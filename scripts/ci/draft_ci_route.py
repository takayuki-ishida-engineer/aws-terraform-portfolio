"""Local proof of the proposed protected-main Exact Manifest and Full+Offline route.

Uses the existing premerge readback validator through a read-only API adapter.
This module does not post a status, run checks, or enable a hosted workflow.
"""
from base64 import b64decode
from dataclasses import asdict
from datetime import datetime, timedelta
import hashlib
import json
import re
import subprocess
from urllib.error import URLError
from urllib.parse import parse_qsl, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

from draft_large_change import full_coverage, independent_tree, local_tree
from draft_trusted_manifest import FUS, identity, require, safe_path, verify_manifest
from integration_catalog import strict_json
from integration_premerge import EVENTS, SAFETY_SHARDS, exact_safety_jobs, latest_ci_run

SAFETY = ".github/workflows/pr-safety-ci.yml"
OFFLINE = ".github/workflows/aws-emulator-contracts.yml"
SHARDS = SAFETY_SHARDS
MAX_CHANGED_FILES = 300
REPOSITORY = "takayuki-ishida-engineer/aws-terraform-portfolio"
_MAIN_READ_PATHS = tuple(re.compile(pattern) for pattern in (
    r"/branches/main(?:/protection/required_status_checks)?",
    r"/pulls/[1-9][0-9]*",
    r"/compare/[a-f0-9]{40}[.]{3}[a-f0-9]{40}",
    r"/git/(?:commits|trees|blobs)/[a-f0-9]{40}",
    r"/actions/workflows/(?:pr-safety-ci|aws-emulator-contracts)[.]yml/runs",
    r"/actions/runs/[1-9][0-9]*(?:/attempts/[1-9][0-9]*/jobs)?",
    r"/commits/[a-f0-9]{40}/check-runs",
))
_MAIN_READ_QUERY = {"head_sha", "event", "check_name", "filter", "per_page", "page"}
QUALIFICATION_DIR = "docs/step3/qualification/"


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, request, fp, code, msg, headers, target):
        require(False, "main-read-redirect")


class MainReadOnly:
    """Main-only GET capability. Its caller supplies the independently trusted reader."""

    repo = REPOSITORY

    def __init__(self, get_json):
        self._read = get_json

    @classmethod
    def from_github(cls, *, token=None):
        """Use GitHub HTTPS GET with the caller's separately authorized read identity."""
        require(token is None or isinstance(token, str) and re.fullmatch(r"[A-Za-z0-9_.-]+", token),
                "main-read-identity")
        opener = build_opener(_NoRedirect())
        headers = {"Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"}
        if token is not None:
            headers["Authorization"] = "Bearer " + token

        def get_json(path):
            request = Request("https://api.github.com/repos/" + cls.repo + path, headers=headers, method="GET")
            try:
                with opener.open(request, timeout=20) as response:
                    require(response.status == 200 and response.headers.get_content_type() == "application/json",
                            "main-read-response")
                    raw = response.read(4 * 1024 * 1024 + 1)
            except URLError as error:
                status = getattr(error, "code", None)
                raise ValueError(f"main-read-http-{status}" if isinstance(status, int) else "main-read-transport") from None
            require(len(raw) <= 4 * 1024 * 1024, "main-read-size")
            try:
                return strict_json(raw.decode("utf-8"))
            except (UnicodeDecodeError, ValueError):
                raise ValueError("main-read-json") from None

        return cls(get_json)

    def get(self, path):
        require(isinstance(path, str) and path.startswith("/") and not path.startswith("//"), "main-read-path")
        require("\\" not in path and not any(ord(c) < 32 for c in path), "main-read-path")
        parsed = urlsplit(path)
        require(not (parsed.scheme or parsed.netloc or parsed.fragment)
                and any(pattern.fullmatch(parsed.path) for pattern in _MAIN_READ_PATHS), "main-read-path")
        try:
            query = parse_qsl(parsed.query, keep_blank_values=True, strict_parsing=True, max_num_fields=6)
        except ValueError:
            require(False, "main-read-query")
        require(len({name for name, _ in query}) == len(query)
                and all(name in _MAIN_READ_QUERY and value for name, value in query), "main-read-query")
        return self._read(path)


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


def complete_tree(api, commit):
    record = api.get("/git/commits/" + commit)
    tree = record["tree"]["sha"]
    require(record["sha"] == commit and re.fullmatch(r"[a-f0-9]{40}", tree), "main-git-subject")
    return record, independent_tree(lambda oid: api.get("/git/trees/" + oid), tree)


def complete_delta(before, after):
    delta = []
    for path in sorted(before.keys() | after.keys()):
        old, new = before.get(path), after.get(path)
        if old == new:
            continue
        require(new is not None and new[:2] == ("100644", "blob")
                and (old is None or old[:2] == new[:2]), "unsafe-main-delta")
        delta.append({"path": path, "status": "A" if old is None else "M", "mode": new[0], "blob": new[2]})
    require(bool(delta), "empty-main-delta")
    return delta


def verify_required_workflow_blobs(base_files, head_files):
    """Bind the complete workflow directory to protected main."""
    for path in (SAFETY, OFFLINE):
        base = base_files.get(path)
        require(base is not None and base[:2] == ("100644", "blob"), "required-workflow-missing-or-changed")
    prefix = ".github/workflows/"
    require({path: row for path, row in base_files.items() if path.startswith(prefix)}
            == {path: row for path, row in head_files.items() if path.startswith(prefix)},
            "required-workflow-missing-or-changed")


# Preserve the original independent readback as a historical fixture only.
PROTECTION_ORIGINAL_SHA256 = (
    "bfd58bee2d9f4f98de4033c24ebe60c5bc56c34af079a145eaa711e172ac89e2",
    "1838ade4097081bd2075895486b54857e3aef75253851feaada64d71ae6f9548",
)


def main_required_checks(value):
    return isinstance(value, dict) and value.get("strict") is True and value.get("checks") == [
        {"context": "PR Safety CI", "app_id": 15368}
    ]


def verify_protection_snapshot(main_bytes, integration_bytes):
    """Check the two pinned readbacks. This snapshot cannot authorize a PR."""
    for raw, sha in zip((main_bytes, integration_bytes), PROTECTION_ORIGINAL_SHA256, strict=True):
        require(isinstance(raw, bytes) and len(raw) <= 65536 and hashlib.sha256(raw).hexdigest() == sha,
                "protection-original-digest")
    main = strict_json(main_bytes.decode())
    integration = strict_json(integration_bytes.decode())
    require(main_required_checks(main["required_status_checks"])
            and all(main[key].get("enabled") is value for key, value in (
                ("enforce_admins", True), ("required_linear_history", True), ("allow_force_pushes", False),
                ("allow_deletions", False), ("required_conversation_resolution", True))), "main-protection-shape")
    require(integration["id"] == 28391004 and integration["source"] == REPOSITORY
            and integration["target"] == "branch" and integration["enforcement"] == "active"
            and integration["conditions"]["ref_name"] == {"include": ["refs/heads/integration/**"], "exclude": []}
            and integration["bypass_actors"] == [] and integration["current_user_can_bypass"] == "never",
            "integration-ruleset-subject")
    rules = integration["rules"]
    by_type = {r["type"]: r for r in rules}
    require(len(rules) == len(by_type) and set(by_type) == {"deletion", "non_fast_forward",
            "required_linear_history", "pull_request", "required_status_checks"}, "integration-ruleset-rules")
    pr = by_type["pull_request"]["parameters"]
    require(pr["allowed_merge_methods"] == ["squash"] and pr["required_review_thread_resolution"] is True,
            "integration-ruleset-pr")
    checks = by_type["required_status_checks"]["parameters"]
    require(checks["strict_required_status_checks_policy"] is True
            and checks["required_status_checks"] == [{"context": name, "integration_id": 15368}
                                                    for name in ("PR Safety CI", "static-contracts",
                                                                 "Integration trusted premerge")],
            "integration-ruleset-checks")
    return {"status": "HISTORICAL_PROTECTION_SNAPSHOT_MATCH", "main_required_checks": 1,
            "integration_required_checks": 3, "fresh_readback": False, "authorizes_execution": False}


def bind_main_pull(api, event, base, repo):
    number = event["number"]
    require(type(number) is int and number > 0 and event["action"] in EVENTS, "pull-event")
    require(event["pull_request"]["base"]["ref"] == "main"
            and event["repository"]["full_name"] == REPOSITORY, "main-only-event")
    branch = api.get("/branches/main")
    required = api.get("/branches/main/protection/required_status_checks")
    require(branch["protected"] is True and branch["commit"]["sha"] == base
            and main_required_checks(required), "protected-base")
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
    base_commit, base_files = complete_tree(api, base)
    head_commit, head_files = complete_tree(api, head)
    merge_commit, merge_files = complete_tree(api, merge)
    verify_required_workflow_blobs(base_files, head_files)
    tree = head_commit["tree"]["sha"]
    require([p["sha"] for p in merge_commit["parents"]] == [base, head]
            and merge_commit["tree"]["sha"] == tree and merge_files == head_files, "pull-test-tree")
    for revision, commit, rows in ((base, base_commit, base_files), (head, head_commit, head_files)):
        local_root = subprocess.run(["git", "--no-replace-objects", "-C", str(repo), "rev-parse",
                                     revision + "^{tree}"], check=True, capture_output=True).stdout.decode().strip()
        require(local_root == commit["tree"]["sha"] and local_tree(repo, local_root) == rows, "main-tree-disagreement")
    delta = complete_delta(base_files, head_files)
    require(type(pr["changed_files"]) is int and pr["changed_files"] == len(delta), "pull-diff-count")
    return ({"head": head, "base": base, "tree": tree, "branch": pr["head"]["ref"], "repo_id": repo_id,
             "number": number, "base_ref": "main", "merge": merge, "parents": [base, head]}, delta)


def read_blob(api, path, oid, mode, repo):
    record = api.get("/git/blobs/" + oid)
    require(record.get("sha") == oid and record.get("encoding") == "base64"
            and type(record.get("size")) is int and isinstance(record.get("content"), str), "main-blob-record")
    try:
        raw = b64decode(record["content"].replace("\n", ""), validate=True)
    except ValueError:
        require(False, "main-blob-base64")
    local = subprocess.run(["git", "--no-replace-objects", "-C", str(repo), "cat-file", "blob", oid],
                           check=True, capture_output=True).stdout
    observed = identity(raw, mode)
    require(safe_path(path) and observed.oid == oid and raw == local and record["size"] == len(raw),
            "main-blob-mismatch")
    return observed


def protected_bytes(api, repo, base, path, expected_sha256):
    require(safe_path(path) and re.fullmatch(r"[a-f0-9]{64}", expected_sha256), "protected-record-identity")
    raw = subprocess.run(["git", "--no-replace-objects", "-C", str(repo), "show", base + ":" + path],
                         check=True, capture_output=True).stdout
    blob = identity(raw, "100644")
    entry = subprocess.run(["git", "--no-replace-objects", "--literal-pathspecs", "-C", str(repo),
                            "ls-tree", "-z", base, "--", path], check=True, capture_output=True).stdout
    require(entry == f"100644 blob {blob.oid}\t{path}\0".encode(), "protected-record-mode-or-path")
    require(blob.sha256 == expected_sha256, "protected-plan-digest")
    # The base tree audit proves the path-to-blob binding. This proves the exact bytes too.
    require(blob == read_blob(api, path, blob.oid, blob.mode, repo), "protected-record-readback")
    return raw


def verify_qualification(api, repo, base, plan, now):
    require(isinstance(plan["qualification"], dict) and set(plan["qualification"]) == FUS,
            "protected-qualification-set")
    for fu, item in plan["qualification"].items():
        require(isinstance(item, dict) and set(item) == {"record_sha256"}, "unqualified-fu:" + fu)
        raw = protected_bytes(api, repo, base, QUALIFICATION_DIR + fu + ".json", item["record_sha256"])
        row = strict_json(raw.decode())
        require(isinstance(row, dict) and set(row) == {"fu", "version", "decision", "registration",
                "gate_status", "valid_until", "inventory_sha256"} and row["fu"] == fu
                and type(row["version"]) is int and row["version"] > 0
                and isinstance(row["decision"], str) and re.fullmatch(r"OD-[A-Z0-9-]+", row["decision"])
                and row["registration"] == "REGISTERED_EXACT" and row["gate_status"] == "CLOSED_FOR_SCOPE"
                and row["inventory_sha256"] == hashlib.sha256(
                    json.dumps(plan["fus"][fu], sort_keys=True, separators=(",", ":")).encode()).hexdigest(),
                "unqualified-fu:" + fu)
        try:
            expiry = datetime.fromisoformat(row["valid_until"])
        except (TypeError, ValueError):
            require(False, "invalid-fu-expiry:" + fu)
        require(expiry.tzinfo is not None and now < expiry, "expired-fu:" + fu)


def full_and_offline(api, pr):
    safety = latest_ci_run(api, pr, "PR Safety CI", SAFETY)
    shards = [latest_ci_run(api, pr, name, SAFETY) for name in SHARDS]
    offline = latest_ci_run(api, pr, "static-contracts", OFFLINE)
    fields = ("run", "attempt", "suite", "app", "workflow", "head", "current_base", "tree", "pr", "merge")
    require(all(all(row[k] == safety[k] for k in fields) for row in shards), "full-shard-origin")
    require(safety["attempt"] == 1 and exact_safety_jobs(safety.get("job_names")), "full-shard-inventory")
    require(len({row["job"] for row in [safety, *shards]}) == 1 + len(SHARDS), "full-shard-duplicate")
    require(offline["run"] != safety["run"] and offline["suite"] != safety["suite"]
            and offline["job"] not in {r["job"] for r in [safety, *shards]}
            and safety["workflow"] == SAFETY and offline["workflow"] == OFFLINE and offline["attempt"] == 1
            and all(offline[k] == safety[k] for k in ("app", "head", "current_base", "tree", "pr", "merge")), "offline-origin")
    return {"safety": safety, "full_shards": shards, "offline_contracts": offline}


def observe(*, api, event, repo, anchor_path, anchor, full_receipt, now):
    """Evaluate independently read Base/API receipts and reread to detect races.

    The trusted caller must establish the anchor, the reviewed validator bytes,
    and separate q3 registrations. The sanitized FULL receipt must come from
    independent job evidence for the latest attempt. Nothing here posts status.
    """
    require(isinstance(api, MainReadOnly), "main-readonly-required")
    require(anchor["base_ref"] == "refs/heads/main" and safe_path(anchor_path)
            and anchor_path == anchor["path"], "anchor-path")
    require(anchor["retrieved_at"].tzinfo is not None and now.tzinfo is not None
            and timedelta(0) <= now - anchor["retrieved_at"] <= timedelta(minutes=30), "anchor-freshness")
    require(anchor["mode"] == "FULL" and anchor["repository"] == api.repo, "anchor-route")
    require(anchor["plan_origin"] == "INDEPENDENT_PROTECTED_MAIN_READBACK", "anchor-origin")
    base = anchor["base"]
    pr, delta = bind_main_pull(api, event, base, repo)
    tree = pr["tree"]
    record = protected_bytes(api, repo, base, anchor_path, anchor["sha256"])
    plan = strict_json(record.decode())
    fields = {"schema", "mode", "valid_until", "fus", "qualification", "coverage"}
    require(isinstance(plan, dict) and set(plan) == fields and type(plan["schema"]) is int
            and plan["schema"] == 1 and plan["mode"] == "FULL", "protected-plan-schema")
    require(isinstance(plan["fus"], dict) and set(plan["fus"]) == FUS
            and all(isinstance(group, dict) and group for group in plan["fus"].values()), "protected-plan-fus")
    planned_paths = [path for group in plan["fus"].values() for path in group]
    require(len(planned_paths) == len(set(planned_paths)) and set(planned_paths) == {row["path"] for row in delta},
            "protected-path-inventory")
    verify_qualification(api, repo, base, plan, now)
    # A committed record cannot contain the SHA of its own commit. Bind exact
    # dynamic identities through the independent readback anchor.
    bound = json.dumps({"base": base, "head": anchor["head"], "tree": anchor["tree"],
                        "valid_until": plan["valid_until"], "fus": plan["fus"]}).encode()
    blobs = {row["path"]: read_blob(api, row["path"], row["blob"], row["mode"], repo) for row in delta}
    binding = verify_manifest(base_ref=anchor["base_ref"], base_sha=pr["base"],
                              expected_base=base, pinned_record_sha256=hashlib.sha256(bound).hexdigest(),
                              protected_record_bytes=bound, candidate_identities=blobs,
                              expected_head_sha=anchor["head"], candidate_head_sha=pr["head"],
                              expected_tree=anchor["tree"], observed_tree=tree, now=now)
    runs = full_and_offline(api, pr)
    safety = runs["safety"]
    require(all(row["tree"] == tree for row in (safety, runs["offline_contracts"])), "receipt-tree")
    require(isinstance(full_receipt, dict) and full_receipt.get("base") == base
            and full_receipt.get("run") == safety["run"] and full_receipt.get("attempt") == safety["attempt"],
            "full-receipt-attempt")
    coverage = plan["coverage"]
    require(isinstance(coverage, dict) and set(coverage) == {"steps", "counts", "baseline_steps", "baseline_counts"},
            "full-expectation-shape")
    coverage_result = full_coverage(coverage["steps"], coverage["counts"], full_receipt, head=pr["head"],
                                    tree=tree, baseline_steps=coverage["baseline_steps"],
                                    baseline_counts=coverage["baseline_counts"])
    require((pr, delta) == bind_main_pull(api, event, base, repo)
            and runs == full_and_offline(api, pr), "subject-changed")
    return {"status": "DRAFT_READBACK", "binding": binding, "coverage": coverage_result, "readback": runs,
            "blobs": {path: asdict(blob) for path, blob in blobs.items()}}
