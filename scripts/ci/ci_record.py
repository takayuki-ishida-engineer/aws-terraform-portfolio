"""Two evidence records of one completed PR Safety run (R10-04).

ci-trusted-context-v1  what GitHub says about the run: repository, run, attempt, pull request, HEAD, base, merge, Tree, mode
full-evidence-v3       what a run in FULL mode proved: digests of the step map and of the expected counts, every job, the gate

The closing job prints both after its own verification. A reader recomputes the digests from the exact HEAD. A record of a
run in IMPACT mode, with a skipped job or with another identity is refused as Full CI evidence.
    python3 scripts/ci/ci_record.py verify <record.json> <40-hex head> <40-hex tree>
"""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import sys

REPO = Path(__file__).resolve().parents[2]
INPUTS = {"catalog_sha256": "scripts/ci/impact_map.json", "counts_sha256": "tests/expected-counts.json", "register_sha256": "tests/prod-source-tests.json"}
CONTEXT = {"schema", "repository", "workflow", "run_id", "run_attempt", "pull_request", "head", "base", "merge", "tested_tree", "mode"}
EVIDENCE = {"schema", "context_sha256", *INPUTS, "plan_sha256", "jobs", "logical_count", "aggregate_gate", "completed_at"}
SHA = re.compile(r"[0-9a-f]{40}")
HEX = re.compile(r"[0-9a-f]{64}")


class RecordError(ValueError):
    """The record is incomplete or does not prove a Full CI."""


def require(condition, reason):
    if not condition:
        raise RecordError(reason)


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()


def inputs(root=REPO):
    return {name: hashlib.sha256((Path(root) / path).read_bytes()).hexdigest() for name, path in INPUTS.items()}


def context(report):
    identity = report["identity"]
    return {"schema": "ci-trusted-context-v1", "repository": identity["GITHUB_REPOSITORY"], "workflow": "PR Safety CI",
            "run_id": identity["GITHUB_RUN_ID"], "run_attempt": identity["GITHUB_RUN_ATTEMPT"], "pull_request": identity["pr"],
            "head": identity["event_head"], "base": report["base"], "merge": report["head"], "tested_tree": report["tested_tree"], "mode": report["mode"]}


def evidence(report, aggregate, root=REPO, now=None):
    """Both records from the verified report of the closing job. FULL mode only; None for IMPACT mode."""
    require(aggregate["status"] == "passed" and aggregate["tested_tree"] == report["tested_tree"], "aggregate")
    if report["mode"] != "FULL":
        return context(report), None
    moment = (now or datetime.now(timezone.utc)).strftime("%Y-%m-%dT%H:%M:%SZ")
    trusted = context(report)
    return trusted, {"schema": "full-evidence-v3", "context_sha256": digest(trusted), **inputs(root), "plan_sha256": report["plan_sha256"],
                     "jobs": aggregate["outcomes"], "logical_count": aggregate["logical_count"], "aggregate_gate": "PASSED", "completed_at": moment}


def verify(trusted, full, *, head, tree, root=REPO, repository="takayuki-ishida-engineer/aws-terraform-portfolio"):
    """Read back both records against the exact HEAD. Returns run ID and attempt."""
    require(isinstance(trusted, dict) and set(trusted) == CONTEXT and trusted["schema"] == "ci-trusted-context-v1", "context_fields")
    require(isinstance(full, dict) and set(full) == EVIDENCE and full["schema"] == "full-evidence-v3", "evidence_fields")
    require(trusted["repository"] == repository and trusted["workflow"] == "PR Safety CI", "other_workflow")
    require(all(SHA.fullmatch(str(trusted[name])) for name in ("head", "base", "merge", "tested_tree")), "identity_form")
    require((trusted["head"], trusted["tested_tree"]) == (head, tree), "other_head")
    require(trusted["mode"] == "FULL" and trusted["run_attempt"] == "1" and str(trusted["run_id"]).isdigit(), "not_a_first_full_run")
    require(full["context_sha256"] == digest(trusted), "other_context")
    require({name: full[name] for name in INPUTS} == inputs(root), "other_catalog_or_counts")
    require(HEX.fullmatch(str(full["plan_sha256"])) is not None, "plan")
    require(isinstance(full["jobs"], dict) and full["jobs"] and set(full["jobs"].values()) == {"success"}, "job_not_successful")
    require(type(full["logical_count"]) is int and full["logical_count"] > 0 and full["aggregate_gate"] == "PASSED", "gate")
    require(re.fullmatch(r"20\d\d-\d\d-\d\dT\d\d:\d\d:\d\dZ", str(full["completed_at"])) is not None, "completed_at")
    return trusted["run_id"], trusted["run_attempt"]


if __name__ == "__main__":
    if len(sys.argv) != 5 or sys.argv[1] != "verify":
        raise SystemExit("usage: ci_record.py verify <record.json> <head> <tree>")
    document = json.loads(Path(sys.argv[2]).read_text(encoding="utf-8"))
    print("verified run %s attempt %s" % verify(document["context"], document["evidence"], head=sys.argv[3], tree=sys.argv[4]))
