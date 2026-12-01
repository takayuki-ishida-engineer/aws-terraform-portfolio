"""Trusted-base Full route and GitHub receipt validation (stdlib only).

This module accepts GitHub API records obtained by the trusted-base publisher,
not output provided by proposed code. It never performs network or Git writes.
"""
import re

SUCCESSOR = "integration/step3-v3"
SUCCESSORS = frozenset((SUCCESSOR, "integration/step3-v4"))
WRAPPER = ".github/workflows/integration-full-ci.yml"
BODY = ".github/workflows/terraform-offline-ci.yml"
PLAN_JOB = "Integration Full route plan"
CALL_JOB = "Integration Full validation"
FULL_JOB = CALL_JOB + " / Credential-free Terraform validation"
SHA = re.compile(r"[0-9a-f]{40}\Z")


class RouteError(ValueError):
    pass


def require(ok, reason):
    if not ok:
        raise RouteError(reason)


def route_mode(contract, decision, base_ref):
    """The exact registered manifest was resolved and scope-checked by the caller."""
    manifests = contract.get("integration_manifests", {})
    routes = contract.get("integration_full_routes", {})
    require(isinstance(manifests, dict) and isinstance(routes, dict), "invalid_route_catalog")
    require(decision in manifests and isinstance(manifests[decision], dict)
            and manifests[decision].get("base_ref") == base_ref,
            "route_manifest_mismatch")
    for key, mode in routes.items():
        require(key in manifests and isinstance(manifests[key], dict)
                and manifests[key].get("base_ref") in SUCCESSORS
                and manifests[key].get("one_shot") is True and mode == "FULL_REQUIRED",
                "invalid_full_route")
    return "FULL" if decision in routes else "IMPACT"


def enforce_risk(mode, risk_required):
    require(mode in ("FULL", "IMPACT") and type(risk_required) is bool, "invalid_route_mode")
    require(mode == "FULL" or not risk_required, "integration_full_required")
    return mode == "FULL"


def validate_caller(env, pr, merge, repository):
    """Bind the actual caller and called-job GitHub contexts, not an input flag.

    Job workflow contexts are provided by GitHub, and both workflow files are
    independently required unchanged by trusted premerge. Unexpected hosted
    context/ref formats are refused pending an exact readback.
    """
    require(pr["base"]["ref"] in SUCCESSORS and type(pr["number"]) is int
            and pr["number"] > 0 and isinstance(merge, str) and SHA.fullmatch(merge), "full_caller_identity")
    require(pr["base"]["repo"]["full_name"] == pr["head"]["repo"]["full_name"] == repository,
            "full_foreign_repository")
    ref = "refs/pull/%d/merge" % pr["number"]
    require(env.get("GITHUB_WORKFLOW_REF") == repository + "/" + WRAPPER + "@" + ref,
            "full_wrong_caller")
    require(env.get("FULL_JOB_WORKFLOW_REF") in (repository + "/" + BODY + "@" + ref,
                                                repository + "/" + BODY + "@" + merge)
            and env.get("FULL_JOB_WORKFLOW_SHA") == merge
            and env.get("FULL_JOB_WORKFLOW_REPOSITORY") == repository,
            "full_wrong_called_workflow")


def _run_identity(run, pr):
    return (type(run.get("id")) is int and run["id"] > 0
            and run.get("path") == WRAPPER and run.get("event") == "pull_request"
            and run.get("head_sha") == pr["head"] and run.get("head_branch") == pr["branch"]
            and run.get("repository", {}).get("id") == pr["repo_id"]
            and run.get("head_repository", {}).get("id") == pr["repo_id"])


def _pull_binding(run, pr):
    rows = run.get("pull_requests")
    require(isinstance(rows, list), "full_pr_inventory")
    # GitHub sometimes returns no PR associations. In FULL mode the called
    # workflow SHA must independently equal the exact current merge commit.
    if rows:
        require(len(rows) == 1 and rows[0].get("number") == pr["number"]
                and rows[0].get("head", {}).get("sha") == pr["head"]
                and rows[0].get("base", {}).get("sha") == pr["base"], "full_pr_identity")
    return bool(rows)


def _called_workflow(attempt, pr, repository, required):
    rows = attempt.get("referenced_workflows")
    require(isinstance(rows, list), "full_reference_inventory")
    if not rows and not required:
        return None
    require(len(rows) == 1, "full_reference_inventory")
    row = rows[0]
    merge_ref = "refs/pull/%d/merge" % pr["number"]
    stem = repository + "/" + BODY + "@"
    require(row.get("sha") == pr["merge"] and row.get("path") in (stem + merge_ref, stem + pr["merge"])
            and row.get("ref", merge_ref) in (merge_ref, pr["merge"]), "full_reference_identity")
    return row["sha"]


def verify_wrapper_readback(*, pr, repository, mode, latest, current, attempt_record,
                            jobs, checks_by_name, other_run_ids):
    """Validate raw API records for the independent wrapper, not a normalized fixture.

    The publisher has already verified same-repo PR, exact merge parents, strict
    ancestor, equal merge/head tree, exact manifest and immutable workflow bytes.
    Raw job names and referenced_workflows are deliberately exact and fail closed.
    """
    require(pr["base_ref"] in SUCCESSORS and mode in ("FULL", "IMPACT"), "full_route_subject")
    require(pr["head_repo"] == pr["base_repo"] == repository, "full_foreign_repository")
    require(all(isinstance(pr[k], str) and SHA.fullmatch(pr[k]) for k in ("base", "head", "merge", "tree"))
            and pr["parents"] == [pr["base"], pr["head"]], "full_route_identity")
    rid, attempt, suite = latest.get("id"), latest.get("run_attempt"), latest.get("check_suite_id")
    require(type(rid) is int and rid > 0 and rid not in other_run_ids
            and type(attempt) is int and attempt > 0 and type(suite) is int and suite > 0,
            "full_run_identity")
    pr_associations = []
    for row in (latest, current, attempt_record):
        require(_run_identity(row, pr) and row["id"] == rid and row.get("check_suite_id") == suite,
                "full_run_identity")
        require(row.get("run_attempt") == attempt, "full_stale_attempt")
        require(row.get("status") == "completed" and row.get("conclusion") == "success",
                "full_run_not_successful")
        pr_associations.append(_pull_binding(row, pr))
    full = mode == "FULL"
    called_sha = _called_workflow(attempt_record, pr, repository, full)
    # In LIGHT mode a skipped call may have no referenced-workflow receipt.
    # Do not infer a matching base from an empty PR inventory.
    require(called_sha is not None or all(pr_associations), "full_route_pr_unbound")
    require(isinstance(jobs, list) and all(isinstance(j, dict) for j in jobs), "full_job_inventory")
    names = [j.get("name") for j in jobs]
    allowed = ([PLAN_JOB, FULL_JOB],) if full else ([PLAN_JOB, CALL_JOB], [PLAN_JOB, FULL_JOB])
    require(any(sorted(names) == sorted(wanted) for wanted in allowed), "full_job_inventory")
    require(all(type(j.get("id")) is int for j in jobs)
            and len({j["id"] for j in jobs}) == len(jobs), "full_job_inventory")
    require(set(checks_by_name) == set(names), "full_check_inventory")
    receipts = []
    for job in jobs:
        name, jid = job["name"], job.get("id")
        conclusion = "success" if name == PLAN_JOB or full else "skipped"
        require(type(jid) is int and jid > 0 and job.get("run_id") == rid
                and job.get("run_attempt") == attempt and job.get("head_sha") == pr["head"]
                and job.get("check_run_url") == f"https://api.github.com/repos/{repository}/check-runs/{jid}",
                "full_job_identity")
        require(job.get("status") == "completed" and job.get("conclusion") == conclusion,
                "full_job_not_expected_outcome")
        checks = checks_by_name[name]
        require(isinstance(checks, list) and checks and all(
            c.get("name") == name and c.get("app", {}).get("id") == 15368
            and c.get("check_suite", {}).get("id") == suite for c in checks), "full_foreign_check")
        matches = [c for c in checks if c.get("id") == jid]
        require(len(matches) == 1, "full_check_inventory")
        check = matches[0]
        require(check.get("head_sha") == pr["head"] and check.get("status") == "completed"
                and check.get("conclusion") == conclusion
                and check.get("details_url") == f"https://github.com/{repository}/actions/runs/{rid}/job/{jid}",
                "full_check_identity_or_outcome")
        receipts.append({"name": name, "job": jid, "check": jid, "conclusion": conclusion})
    return {"run": rid, "attempt": attempt, "suite": suite, "workflow": WRAPPER,
            "head": pr["head"], "base": pr["base"], "merge": pr["merge"], "tree": pr["tree"],
            "mode": mode, "called_workflow_sha": called_sha, "jobs": sorted(receipts, key=lambda x: x["name"])}


def validate_direct_caller(env):
    """The legacy main automatic/dispatch path must not be called by a different workflow."""
    repo = env.get('GITHUB_REPOSITORY', '')
    ref = env.get('GITHUB_WORKFLOW_REF', '')
    prefix = repo + '/' + BODY + '@'
    require(re.fullmatch(r'[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+', repo) is not None
            and ref.startswith(prefix) and bool(ref[len(prefix):]), 'full_wrong_direct_caller')
