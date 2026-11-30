"""CI-FIX trusted-base premerge and offline contract helpers.
Only the exact same-repository HEAD status may be written by the protected job.
Never execute proposed code, checkout proposed files, use AWS or mutate Git refs.
"""
from __future__ import annotations
import hashlib,json,re
from datetime import datetime,timezone,timedelta

class Refusal(ValueError):pass

def require(ok,msg):
    if not ok: raise Refusal(msg)

def canonical(x): return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest()
SHA=re.compile(r'[0-9a-f]{40}\Z')
ROOT_LOCK = re.compile(r"infra/services/[a-z0-9-]+/[a-z0-9-]+/[a-z0-9-]+/\.terraform\.lock\.hcl\Z")
BASES={'integration/proof-01','integration/step3','integration/step3-v3'}
CHECKS={
    'PR Safety CI':('.github/workflows/pr-safety-ci.yml','pull_request'),
    'static-contracts':('.github/workflows/aws-emulator-contracts.yml','pull_request'),
}
PROTECTED=('.github/','scripts/ci/','scripts/repository-hygiene/')

def check_premerge(*, pr, base_readback, manifest, expected_manifest_digest, diff, runs, checks, now):
    """Validate anchored, independently read data. Caller may not supply trust anchors from HEAD."""
    repo=base_readback['repo'];base=base_readback['base'];head=pr['head'];tree=pr['tree'];merge=pr['merge']
    require(pr['state']=='open' and pr['base_ref'] in BASES and pr['head_repo']==pr['base_repo']==repo,'invalid_pr')
    require(all(SHA.fullmatch(x) for x in (base,head,tree,merge)), 'invalid_git_identity')
    require(pr['base']==base and pr['parents']==[base,head] and pr['tree']==base_readback['tested_tree'] and base_readback['merge_tree']==tree,'stale_base_or_tree')
    require(pr['number']==manifest['pr'] and pr['base_ref']==manifest['base_ref'] and pr['branch']==manifest['head_ref'] and manifest['base']==base,'manifest_pr_mismatch')
    require(canonical(manifest)==expected_manifest_digest,'manifest_anchor_mismatch')
    require(base_readback['strict'] is True and base_readback['active_runs']==0 and base_readback['unresolved_threads']==0,'queue_or_ruleset')
    stamp=datetime.fromisoformat(base_readback['retrieved_at'])
    require(stamp.tzinfo and now.tzinfo and timedelta(0)<=now-stamp<=timedelta(minutes=30),'stale_readback')
    require(diff['complete'] is True and diff['total']==len(diff['entries']) and 0<diff['total']<=300,'incomplete_diff')
    paths=[]
    for row in diff['entries']:
        path=row['path'];require(isinstance(path,str) and path and not path.startswith('/') and '\\' not in path and all(x not in ('','.','..') for x in path.split('/')),'unsafe_path')
        require(not path.startswith(PROTECTED),'protected_path')
        require(row['status'] in ('A','M') and row['mode']=='100644' and SHA.fullmatch(row['blob']),'unsupported_change')
        paths.append(path)
    require(len(paths)==len(set(paths)) and set(paths)==set(manifest['paths']) and len(manifest['paths'])==len(set(manifest['paths'])),'writer_scope_mismatch')
    require(len(runs)==2 and len({r['id'] for r in runs})==2,'run_inventory')
    require(len(checks)==2 and len({r['name'] for r in checks})==2 and {r['name'] for r in checks}==set(CHECKS),'check_inventory')
    for check in checks:
        workflow,event=CHECKS[check['name']]
        matches=[r for r in runs if r['id']==check['run_id']]
        require(len(matches)==1,'check_run_binding');run=matches[0]
        require(check['app_id']==15368 and run['app_id']==15368,'wrong_app')
        require(check['head_sha'] in (head,merge) and run['head_sha']==head and run['base_sha']==base and run['tested_tree']==tree and run['repo']==repo and run['pr']==pr['number'],'check_identity_mismatch')
        require(run['workflow']==workflow and run['event']==event,'wrong_workflow_origin')
        require(run['attempt']==check['attempt'] and run['latest_attempt']==run['attempt'] and run['attempt']>=1,'stale_attempt')
        require(run['status']==check['status']=='completed' and run['conclusion']==check['conclusion']=='success','check_not_successful')
        if check['name']=='PR Safety CI':require(run['mode']=='IMPACT' and run['full_selected'] is False,'integration_full_selection')
    # Not a merge authorization or a claim that GitHub attaches target-event checks to HEAD.
    return {'status':'FIXTURE_READBACK_VALID','head':head,'base':base,'tested_tree':tree,'native_required_check_association':'UNVERIFIED_HOSTED'}


def qualified_lock_reuse(*, path, old_blob, new_blob, approved_lock_blobs, manifest_paths):
    """Narrow D-4 candidate: exact bytes, no new HCL parser or provider adoption.
    Trusted base adapter must resolve actual bytes/digests and fixed qualification.
    Nonidentical content or delete remains a scoped qualification requirement.
    """
    require(path in manifest_paths and ROOT_LOCK.fullmatch(path) is not None,'lock_path_not_registered')
    require(new_blob is not None and SHA.fullmatch(new_blob),'lock_removed_or_invalid')
    require(new_blob in approved_lock_blobs,'unknown_lock_bytes')
    if old_blob is not None: require(old_blob in approved_lock_blobs,'unqualified_old_lock')
    return 'EXACT_QUALIFIED_BYTES_ONLY'


def registration_binding(*, fu, fragment_digest, count_digest, checks, base_registrations, base_selectable):
    """A proposed FU registration has no authority until it appears in the reviewed base."""
    require(fu in base_registrations,'unregistered_fragment')
    record=base_registrations[fu]
    require(fragment_digest==record['fragment_digest'] and count_digest==record['count_digest'],'fragment_digest_mismatch')
    require(isinstance(checks,list) and checks and len(set(checks))==len(checks) and set(checks)<=set(base_selectable) and checks==record['checks'],'unregistered_check')
    return 'REGISTERED_FIXTURE'

# Trusted runtime boundary. Raw API bodies are hashed, never logged wholesale.
import os
import sys
import time
import subprocess
import urllib.request
import urllib.parse
import urllib.error
from pathlib import Path

CONTEXT = "Integration trusted premerge"
API = "https://api.github.com"
TRUSTED_PATH = ".github/workflows/integration-premerge.yml"
CONTRACT = "scripts/ci/integration_contract.json"
REPO = re.compile(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+\Z")
EVENTS = {"opened", "synchronize", "reopened", "ready_for_review"}

class NotReady(Refusal): pass
class Stale(Refusal): pass

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise Refusal("unexpected_api_redirect")

class GitHub:
    def __init__(self, repo, token, summary):
        require(REPO.fullmatch(repo) is not None and bool(token), "invalid_api_context")
        self.repo, self.token, self.summary = repo, token, summary
        self.root = API + "/repos/" + repo
        self.opener = urllib.request.build_opener(NoRedirect())

    def request(self, path, payload=None):
        require(path.startswith("/") and not path.startswith("//") and "\\" not in path, "invalid_api_path")
        headers = {"Accept": "application/vnd.github+json", "Authorization": "Bearer " + self.token,
                   "X-GitHub-Api-Version": "2022-11-28", "User-Agent": "portfolio-trusted-premerge"}
        if payload is not None:
            headers["Content-Type"] = "application/json"
        req = urllib.request.Request(self.root + path, headers=headers,
                    data=None if payload is None else json.dumps(payload).encode(),
                    method="GET" if payload is None else "POST")
        try:
            with self.opener.open(req, timeout=20) as response:
                raw = response.read(20_000_001)
                require(len(raw) <= 20_000_000, "api_response_too_large")
                digest = hashlib.sha256(raw).hexdigest()
                # JSON-escaped URI and hash only; no token, response data or untrusted Markdown.
                self.summary.write(json.dumps({"method": req.method, "path": path, "sha256": digest}) + "\n")
                self.summary.flush()
                return json.loads(raw)
        except (urllib.error.URLError, OSError, ValueError) as exc:
            raise Refusal("github_read_or_write_failed") from exc

    def get(self, path):
        return self.request(path)

    def status(self, head, state, run, attempt):
        require(SHA.fullmatch(head) and state in ("pending", "success", "failure", "error"), "invalid_status_subject")
        require(type(run) is int and run > 0 and type(attempt) is int and attempt > 0, "invalid_status_run")
        url = f"https://github.com/{self.repo}/actions/runs/{run}/attempts/{attempt}"
        response = self.request("/statuses/" + head, {"context": CONTEXT, "state": state,
                "target_url": url, "description": "Trusted exact-HEAD premerge " + state})
        require(type(response.get("id")) is int and response["id"] > 0
                and isinstance(response.get("created_at"), str) and bool(response["created_at"]),
                "invalid_status_receipt")
        self.summary.write(json.dumps({"status_id": response["id"], "created_at": response["created_at"],
                "head": head, "state": state, "context": CONTEXT, "target_url": url,
                "run": run, "attempt": attempt}, sort_keys=True) + "\n")
        self.summary.flush()
        return response


def pages(api, path, field=None):
    """Bounded complete listing; reject excess or inconsistent inventory."""
    rows = []
    sep = "&" if "?" in path else "?"
    for page in range(1, 11):
        doc = api.get(path + sep + f"per_page=100&page={page}")
        batch = doc if field is None else doc[field]
        require(isinstance(batch, list) and len(batch) <= 100, "invalid_api_page")
        rows.extend(batch)
        if len(batch) < 100:
            if field is not None and "total_count" in doc:
                require(doc["total_count"] == len(rows), "incomplete_api_inventory")
            ids = [r.get("id") for r in rows]
            require(all(type(i) is int for i in ids) and len(ids) == len(set(ids)), "duplicate_api_id")
            return rows
    raise Refusal("api_inventory_ceiling")


def safe_template_path(path):
    return isinstance(path, str) and not path.startswith("/") and "\\" not in path and all(x not in ("", ".", "..") for x in path.split("/")) and not path.startswith(PROTECTED)


def bind_template(contract, *, pr, delta, current_base, expected_repo, history):
    """Contract must be read from verified base by trusted runtime; no supplied digest."""
    store = contract.get("integration_manifests")
    require(isinstance(store, dict), "NOT_REGISTERED:manifest_store")
    matches = [(decision, row) for decision, row in store.items() if row.get("base_ref") == pr["base_ref"] and row.get("head_ref") == pr["branch"]]
    require(len(matches) == 1, "NOT_REGISTERED:exact_manifest")
    decision, template = matches[0]
    require(decision.startswith("OD-") and set(template) in ({"base_ref", "head_ref", "paths", "one_shot"}, {"base_ref", "head_ref", "paths", "one_shot", "negative_paths"}), "manifest_shape")
    require(template["one_shot"] is True, "manifest_not_one_shot")
    require(pr["state"] == "open" and pr["base_ref"] in BASES and pr["head_repo"] == pr["base_repo"] == expected_repo, "invalid_pr")
    require(type(pr["number"]) is int and pr["number"] > 0, "invalid_pr_number")
    require(all(isinstance(x, str) and SHA.fullmatch(x) for x in (pr["base"], pr["head"], pr["tree"], pr["merge"], current_base)), "invalid_git_identity")
    require(pr["base"] == current_base and pr["parents"] == [current_base, pr["head"]], "stale_base")
    require(all(not row.get("merged_at") for row in history), "branch_reuse")
    paths = template["paths"]
    require(isinstance(paths, list) and paths and all(safe_template_path(x) for x in paths) and len(set(paths)) == len(paths), "unsafe_template_paths")
    require(delta["complete"] is True and 0 < delta["total"] <= 300 and delta["total"] == len(delta["entries"]), "incomplete_diff")
    observed = []
    for entry in delta["entries"]:
        require(set(entry) == {"path", "status", "mode", "blob"} and safe_template_path(entry["path"]) and entry["status"] in ("A", "M") and entry["mode"] == "100644" and SHA.fullmatch(entry["blob"]), "unsafe_delta")
        observed.append(entry["path"])
    require(len(observed) == len(set(observed)) and set(observed) == set(paths), "writer_scope_mismatch")
    from integration_full_route import route_mode, RouteError
    try:
        mode = route_mode(contract, decision, pr["base_ref"])
    except RouteError as exc:
        raise Refusal(str(exc)) from exc
    return {"decision": decision, "template_sha256": canonical(template), "pr": pr["number"], "base": current_base, "head": pr["head"], "tree": pr["tree"], "paths": sorted(paths), "mode": mode}


def tree_readback(api, commit):
    require(SHA.fullmatch(commit) is not None, "invalid_git_identity")
    obj = api.get("/git/commits/" + commit)
    require(obj.get("sha") == commit, "git_commit_mismatch")
    tree = obj["tree"]["sha"]
    require(SHA.fullmatch(tree) is not None, "invalid_git_tree")
    data = api.get("/git/trees/" + tree + "?recursive=1")
    require(data.get("sha") == tree and data.get("truncated") is False, "incomplete_git_tree")
    rows = {}
    for entry in data["tree"]:
        if entry["type"] == "tree": continue
        path = entry["path"]
        require(path not in rows and SHA.fullmatch(entry["sha"]) is not None, "duplicate_or_invalid_tree_entry")
        rows[path] = (entry["mode"], entry["type"], entry["sha"])
    return obj, rows


def exact_diff(before, after):
    changes = []
    for path in sorted(before.keys() | after.keys()):
        old, new = before.get(path), after.get(path)
        if old == new: continue
        require(new is not None, "unsupported_change:delete")
        require(new[1] == "blob" and new[0] == "100644", "unsupported_change:mode_or_type")
        changes.append({"path": path, "status": "A" if old is None else "M", "mode": new[0], "blob": new[2]})
    require(0 < len(changes) <= 300, "incomplete_diff")
    return {"complete": True, "total": len(changes), "entries": changes}


def current_pr(api, event, base_checkout):
    number = event["number"]
    require(type(number) is int and number > 0 and event["action"] in EVENTS, "invalid_event")
    pr = api.get(f"/pulls/{number}")
    require(pr["number"] == number and pr["state"] == "open", "pr_not_open")
    base, head = pr["base"], pr["head"]
    require(base["repo"]["full_name"] == head["repo"]["full_name"] == api.repo and base["repo"]["id"] == head["repo"]["id"] == event["repository"]["id"], "foreign_repository")
    require(base["ref"] in BASES and all(SHA.fullmatch(x) for x in (base["sha"], head["sha"])), "invalid_pr")
    for side in ("base", "head"):
        if any(pr[side][k] != event["pull_request"][side][k] for k in ("ref", "sha")):
            raise Stale("stale_event")
    ref = api.get("/git/ref/heads/" + urllib.parse.quote(base["ref"], safe="/"))
    if ref.get("ref") != "refs/heads/" + base["ref"] or ref["object"]["sha"] != base["sha"] or base_checkout != base["sha"]:
        raise Stale("stale_base")
    return pr


def bind_pull(api, event, checkout):
    raw = current_pr(api, event, checkout)
    base, head = raw["base"], raw["head"]
    compare = api.get("/compare/" + base["sha"] + "..." + head["sha"])
    require(compare.get("behind_by") == 0 and compare.get("merge_base_commit", {}).get("sha") == base["sha"], "base_not_ancestor")
    b, bt = tree_readback(api, base["sha"])
    h, ht = tree_readback(api, head["sha"])
    merge = raw.get("merge_commit_sha")
    if not isinstance(merge, str) or not SHA.fullmatch(merge): raise NotReady("merge_tree_unavailable")
    m, mt = tree_readback(api, merge)
    require([x["sha"] for x in m["parents"]] == [base["sha"], head["sha"]] and h["tree"]["sha"] == m["tree"]["sha"] and ht == mt, "stale_base_or_tree")
    require({p:v for p,v in bt.items() if p.startswith(".github/workflows/")} == {p:v for p,v in ht.items() if p.startswith(".github/workflows/")}, "workflow_changed")
    delta = exact_diff(bt, mt)
    require(raw["changed_files"] == delta["total"], "incomplete_diff")
    return {"state": "open", "number": raw["number"], "base_ref": base["ref"], "head_repo": api.repo, "base_repo": api.repo, "branch": head["ref"], "repo_id": base["repo"]["id"], "base": base["sha"], "head": head["sha"], "tree": h["tree"]["sha"], "merge": merge, "parents": [base["sha"], head["sha"]]}, delta


def latest_ci_run(api, pr, name, path):
    workflow = path.rsplit("/", 1)[1]
    runs = pages(api, f"/actions/workflows/{workflow}/runs?head_sha={pr['head']}&event=pull_request", "workflow_runs")
    if not runs: raise NotReady("ci_not_created")
    run = max(runs, key=lambda r:(r["created_at"], r["id"]))
    require(run["path"] == path and run["event"] == "pull_request" and run["head_sha"] == pr["head"] and run["head_branch"] == pr["branch"] and run["repository"]["id"] == run["head_repository"]["id"] == pr["repo_id"], "run_identity")
    if run["status"] != "completed": raise NotReady("ci_running")
    require(run["conclusion"] == "success", "ci_not_success")
    rid, attempt = run["id"], run["run_attempt"]
    require(type(attempt) is int and attempt > 0, "run_attempt_identity")
    # The latest attempt must be verified by the run endpoint, not merely an arbitrary job.
    current = api.get(f"/actions/runs/{rid}")
    require(current["id"] == rid and current["run_attempt"] == attempt and current["check_suite_id"] == run["check_suite_id"] and current["status"] == "completed" and current["conclusion"] == "success", "stale_attempt")
    jobs = pages(api, f"/actions/runs/{rid}/attempts/{attempt}/jobs", "jobs")
    candidates = [j for j in jobs if j["name"] == name]
    require(len(candidates) == 1, "job_inventory")
    job = candidates[0]; jid = job["id"]
    require(job["run_id"] == rid and job["run_attempt"] == attempt and job["head_sha"] == pr["head"] and job["status"] == "completed" and job["conclusion"] == "success" and job["check_run_url"] == f"https://api.github.com/repos/{api.repo}/check-runs/{jid}", "job_identity_or_outcome")
    checks = pages(api, f"/commits/{pr['head']}/check-runs?check_name={urllib.parse.quote(name,safe='')}&filter=all", "check_runs")
    require(checks and all(c["name"] == name and c["app"]["id"] == 15368 and c["check_suite"]["id"] == run["check_suite_id"] for c in checks), "foreign_check_suite_or_app")
    matches = [c for c in checks if c["id"] == jid]
    require(len(matches) == 1, "missing_required_check")
    check = matches[0]
    require(check["head_sha"] == pr["head"] and check["status"] == "completed" and check["conclusion"] == "success" and check["details_url"] == f"https://github.com/{api.repo}/actions/runs/{rid}/job/{jid}", "check_identity_or_outcome")
    # Tested tree inference is justified by strict ancestor + equal current merge/head tree and unchanged workflow blobs.
    # Do not claim historical merge SHA from an empty run.pull_requests array.
    return {"run": rid, "attempt": attempt, "job": jid, "check": jid, "suite": run["check_suite_id"], "app": 15368, "workflow": path, "head": pr["head"], "current_base": pr["base"], "tree": pr["tree"], "tree_basis": "strict_ancestor_equal_tree_and_trusted_workflow"}


def latest_wrapper_readback(api, pr, mode, other_run_ids):
    """Read only the trusted GitHub API; never consume a proposed-code receipt."""
    from integration_full_route import WRAPPER, PLAN_JOB, CALL_JOB, FULL_JOB, verify_wrapper_readback, RouteError
    workflow = WRAPPER.rsplit('/', 1)[1]
    runs = pages(api, f"/actions/workflows/{workflow}/runs?head_sha={pr['head']}&event=pull_request", "workflow_runs")
    if not runs:
        raise NotReady("full_route_run_not_created")
    latest = max(runs, key=lambda r: (r['created_at'], r['id']))
    if latest['status'] != 'completed':
        raise NotReady("full_route_run_pending")
    rid, attempt = latest['id'], latest['run_attempt']
    require(type(rid) is int and rid > 0 and type(attempt) is int and attempt > 0, "full_run_identity")
    current = api.get(f"/actions/runs/{rid}")
    attempted = api.get(f"/actions/runs/{rid}/attempts/{attempt}")
    jobs = pages(api, f"/actions/runs/{rid}/attempts/{attempt}/jobs", "jobs")
    names = [j.get("name") for j in jobs]
    require(len(names) == 2 and all(isinstance(n, str) for n in names)
            and (set(names) == {PLAN_JOB, FULL_JOB} or
                 (mode == "IMPACT" and set(names) == {PLAN_JOB, CALL_JOB})), "full_job_inventory")
    checks = {}
    for job in jobs:
        name = job['name']
        require(isinstance(name, str) and name not in checks, "full_job_inventory")
        checks[name] = pages(api, f"/commits/{pr['head']}/check-runs?check_name={urllib.parse.quote(name, safe='')}&filter=all", "check_runs")
    try:
        return verify_wrapper_readback(pr=pr, repository=api.repo, mode=mode, latest=latest,
            current=current, attempt_record=attempted, jobs=jobs, checks_by_name=checks,
            other_run_ids=other_run_ids)
    except RouteError as exc:
        raise Refusal(str(exc)) from exc


def required_route_runs(api, pr, binding):
    """Existing two checks are mandatory for all; successor has a separate wrapper receipt."""
    from integration_full_route import SUCCESSOR
    runs = [latest_ci_run(api, pr, name, path) for name, (path, _) in CHECKS.items()]
    require(len({r['run'] for r in runs}) == len(runs), 'duplicate_required_run')
    if pr['base_ref'] == SUCCESSOR:
        mode = binding['mode']
        if mode == 'FULL':
            # An aggregate success alone is not a witness that all Full-mode
            # shards ran. Bind each successful job to the same latest attempt.
            safety = runs[0]
            shards = [latest_ci_run(api, pr, name, CHECKS['PR Safety CI'][0])
                      for name in ('PR Safety plan', 'PR Safety contracts', 'PR Safety Terraform')]
            identity = ('run', 'attempt', 'suite', 'app', 'workflow', 'head', 'current_base', 'tree')
            require(all(all(row[k] == safety[k] for k in identity) for row in shards)
                    and len({row['job'] for row in [safety, *shards]}) == 4,
                    'full_pr_safety_shard_identity')
            safety = {**safety, 'full_shards': shards}
            runs[0] = safety
        runs.append(latest_wrapper_readback(api, pr, mode, {r['run'] for r in runs}))
    return runs


def verify_status_history(api, pr, run_id, attempt):
    statuses = pages(api, f"/commits/{pr['head']}/statuses")
    for status in statuses:
        if status.get("context") != CONTEXT: continue
        require(status.get("creator", {}).get("login") == "github-actions[bot]", "wrong_status_creator")
        match = re.fullmatch(re.escape(f"https://github.com/{api.repo}/actions/runs/") + r"([1-9][0-9]*)/attempts/([1-9][0-9]*)", status.get("target_url") or "")
        require(match is not None, "wrong_status_url")
        rid, att = map(int, match.groups())
        source = api.get(f"/actions/runs/{rid}/attempts/{att}")
        require(source["id"] == rid and source["run_attempt"] == att and source["path"] == TRUSTED_PATH and source["event"] == "pull_request_target" and source["head_sha"] == pr["head"] and source["head_branch"] == pr["branch"] and source["repository"]["id"] == pr["repo_id"], "wrong_status_origin")
        require(not source["pull_requests"] or any(row["number"] == pr["number"] for row in source["pull_requests"]), "wrong_status_origin")
        # Historical runs may have an empty pull_requests array. Verify their
        # trusted origin here; latest status ID is bound to the POST receipt
        # in the independent pre-merge readback.
    return True


def read_base_contract(base):
    require(SHA.fullmatch(base) is not None, "invalid_base")
    checkout = subprocess.run(["git", "rev-parse", "HEAD"], check=True, capture_output=True, text=True).stdout.strip()
    require(checkout == base, "trusted_checkout_not_base")
    content = subprocess.run(["git", "show", base + ":" + CONTRACT], check=True, capture_output=True).stdout
    from integration_catalog import strict_json
    return strict_json(content.decode("utf-8")), hashlib.sha256(content).hexdigest()


def main():
    require(os.environ.get("GITHUB_EVENT_NAME") == "pull_request_target", "untrusted_event")
    event = json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_text())
    base = os.environ["GITHUB_SHA"]
    run, attempt = int(os.environ["GITHUB_RUN_ID"]), int(os.environ["GITHUB_RUN_ATTEMPT"])
    contract, digest = read_base_contract(base)
    with Path(os.environ["GITHUB_STEP_SUMMARY"]).open("a", encoding="utf-8") as summary:
        api = GitHub(os.environ["GITHUB_REPOSITORY"], os.environ["PREMERGE_TOKEN"], summary)
        subject = current_pr(api, event, base)["head"]["sha"]
        summary.write(json.dumps({"event": "pull_request_target", "pr": event["number"], "head": subject, "base": base, "run": run, "attempt": attempt, "contract_sha256": digest}) + "\n")
        api.status(subject, "pending", run, attempt)
        deadline = time.monotonic() + 50 * 60
        result = "error"
        try:
            while True:
                try:
                    pr, delta = bind_pull(api, event, base)
                    head_query = urllib.parse.quote(api.repo.split("/")[0] + ":" + pr["branch"], safe="")
                    base_query = urllib.parse.quote(pr["base_ref"], safe="")
                    history = pages(api, f"/pulls?state=all&head={head_query}&base={base_query}")
                    binding = bind_template(contract, pr=pr, delta=delta, current_base=base, expected_repo=api.repo, history=history)
                    runs = required_route_runs(api, pr, binding)
                    verify_status_history(api, pr, run, attempt)
                    # Re-read current PR and required run identities immediately before success.
                    current, current_delta = bind_pull(api, event, base)
                    require(current == pr and current_delta == delta, "pr_changed_during_readback")
                    require(runs == required_route_runs(api, pr, binding), "ci_changed_during_readback")
                    summary.write(json.dumps({"binding": binding, "required_runs": runs, "result": "success", "run": run, "attempt": attempt}, sort_keys=True) + "\n")
                    summary.flush()
                    result = "success"
                    break
                except NotReady:
                    if time.monotonic() >= deadline: raise Refusal("premerge_timeout")
                    time.sleep(min(60, max(0, deadline - time.monotonic())))
        except Stale:
            # Never overwrite a new event's HEAD or claim success on a stale base.
            result = "error"
        except Refusal as exc:
            result = "error" if str(exc) == "premerge_timeout" else "failure"
            print("Trusted premerge refused:", str(exc))
        finally:
            api.status(subject, result, run, attempt)
        return 0 if result == "success" else 1

if __name__ == "__main__":
    try:
        sys.exit(main())
    except (Refusal, KeyError, TypeError, ValueError, OSError, subprocess.CalledProcessError):
        print("Trusted premerge failed closed")
        sys.exit(1)
