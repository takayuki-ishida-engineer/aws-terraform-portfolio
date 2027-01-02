#!/usr/bin/env python3
"""Always-on PR Safety checks (Owner decision 2026-11-23), offline and credential-free.

* ``workflows``: every workflow keeps its safety invariants: read-only token, no
  secrets or cloud credentials, SHA-pinned actions, standard ubuntu-24.04 runners,
  job timeouts, a waiting run that no later run replaces, checkout without persisted
  credentials, no caches, artifacts, registry pushes or self-hosted runners, the
  exact allowed triggers per workflow, the pinned input of the Owner's Emulator
  rehearsal dispatch, and the fixed Full CI and PR Safety CI check names and timeouts.
* ``secrets``: no tracked file holds a credential-shaped value or a private key,
  and no credential-like file name is tracked.
* ``guards``: every real AWS/EKS operation entry point is refused under CI markers
  before it reads input or starts a process that could reach AWS or a cluster.
* ``changed``: the changed files of a pull request parse (Python, JSON, YAML, shell)
  and introduce no whitespace errors (git diff --check). The evidence ledger only
  grows, and its two generated files are exactly what the tools write.

Nothing here calls AWS, Kubernetes or any network service.
"""
import argparse
import ast
import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True
REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "kubernetes/vendor/pyyaml"))
import yaml  # noqa: E402

WORKFLOWS = ".github/workflows"
PINNED = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_./-]+@[0-9a-f]{40}$")
ALLOWED_TRIGGERS = {
    "terraform-offline-ci.yml": {"workflow_dispatch", "workflow_call"},
    "integration-full-ci.yml": {"pull_request"},
    "pr-safety-ci.yml": {"pull_request"},
    "aws-emulator-contracts.yml": {"pull_request", "push"},
    "aws-emulator-rehearsal.yml": {"workflow_dispatch"},
    "aws-emulator-verification.yml": {"workflow_dispatch"},
    "integration-premerge.yml": {"pull_request_target"},
}
# OD-CI-CONS-01: the reviewed workflow set is closed. A new workflow file needs its own
# decision, an ALLOWED_TRIGGERS entry, a closure requalification and a raised budget here.
WORKFLOW_BUDGET = 7
# Workflows whose result a pull request needs: a waiting run stays (AUD-63, G2-002).
QUEUED = {"pr-safety-ci.yml", "terraform-offline-ci.yml", "aws-emulator-contracts.yml"}
# The rehearsal starts only on the Owner's dispatch. Its one input is pinned here.
REHEARSAL_DISPATCH = {"inputs": {"scenario": {
    "description": "all (every supported root) or one root; network-full stops at create on the known security group gap",
    "required": True, "type": "choice", "options": ["all", "network", "network-full", "tfstate", "api"], "default": "all",
}}}
FORBIDDEN_TEXT = [
    (re.compile(r"\$\{\{\s*secrets\."), "secrets-context"),
    (re.compile(r"\bgithub\.token\b|\bGITHUB_TOKEN\b"), "github-token"),
    (re.compile(r"pull_request_target|workflow_run\b"), "privileged-trigger"),
    (re.compile(r"id-token\s*:"), "oidc-token"),
    (re.compile(r"aws-actions/|configure-aws-credentials|AWS_ACCESS_KEY_ID\s*:|AWS_SECRET_ACCESS_KEY\s*:|AWS_SESSION_TOKEN\s*:"), "aws-credentials"),
    (re.compile(r"actions/cache|actions/upload-artifact|actions/download-artifact|docker/login-action|docker push|\bgit push\b"), "persistence-or-push"),
    (re.compile(r"self-hosted|larger-runner|ubuntu-latest"), "runner"),
    (re.compile(r"cancel-in-progress:\s*true"), "cancelling-concurrency"),
]
HARD_CODED_COUNT = re.compile(r"testsRun != \d|MUTATIONS\) != \d|['\"](?:native_tests|semantic_mutations|passed)['\"]: ?\d"
                              r"|native_tests=\d|_rejections\"?\)? ?!= ?\d|source_mutations\"?\)? ?!= ?\d")
EXPECTED_JOB_ENV = {
    "TF_IN_AUTOMATION": "true", "TF_INPUT": "false", "CHECKPOINT_DISABLE": "1", "PYTHONDONTWRITEBYTECODE": "1",
    "AWS_EC2_METADATA_DISABLED": "true", "AWS_SHARED_CREDENTIALS_FILE": "/dev/null", "AWS_CONFIG_FILE": "/dev/null",
}
SECRET_PATTERNS = [
    (re.compile(r"\b(?:AKIA|ASIA|ABIA|ACCA)[A-Z0-9]{16}\b"), "aws-access-key-id"),
    (re.compile(r"(?i)aws_?secret_?access_?key[\"']?\s*[:=]\s*[\"']?[A-Za-z0-9/+]{40}(?![A-Za-z0-9/+=])"), "aws-secret-access-key"),
    (re.compile(r"-----BEGIN (?:[A-Z0-9]+ )*PRIVATE KEY(?: BLOCK)?-----"), "private-key"),
    (re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{36,255}|github_pat_[A-Za-z0-9_]{22,255})\b"), "github-token"),
    (re.compile(r"\bxox[abprs]-[A-Za-z0-9-]{10,}\b"), "slack-token"),
    (re.compile(r"\bsk-ant-[A-Za-z0-9_-]{20,}\b"), "anthropic-key"),
    (re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b"), "google-api-key"),
]
SECRET_NAMES = re.compile(r"(?i)(?:^|/)(?:\.env(?:\.[^/]*)?|[^/]*\.pem|[^/]*\.key|[^/]*\.p12|[^/]*\.pfx|[^/]*\.jks|id_(?:rsa|dsa|ecdsa|ed25519)"
                          r"|\.netrc|\.npmrc|\.pypirc|credentials(?:\.json)?|kubeconfig|[^/]*\.kubeconfig|terraform\.rc|\.terraformrc)$")
SECRET_NAME_ALLOW = {".env.example"}
GUARD_COMMANDS = [
    (["scripts/local-workflow/run.py", "network", "plan", "--terraform", "/nonexistent", "--aws", "/nonexistent"], "live_refused_in_ci"),
    (["scripts/local-workflow/run.py", "network", "apply", "--terraform", "/nonexistent", "--aws", "/nonexistent"], "live_refused_in_ci"),
    (["scripts/local-workflow/run.py", "network", "destroy", "--terraform", "/nonexistent", "--aws", "/nonexistent"], "live_refused_in_ci"),
    (["scripts/local-workflow/handoff.py", "network", "--terraform", "/nonexistent"], "live_refused_in_ci"),
    (["scripts/local-workflow/eks_tunnel.py", "kubeconfig", "--terraform", "/nonexistent", "--aws", "/nonexistent"], "live_refused_in_ci"),
    (["scripts/local-workflow/eks_tunnel.py", "start", "--terraform", "/nonexistent", "--aws", "/nonexistent"], "live_refused_in_ci"),
    (["scripts/local-workflow/empty_bucket.py", "--aws", "/nonexistent", "acme-dev-s3-tfstate"], "live_refused_in_ci"),
    (["scripts/local-workflow/k8s_certs.py", "register", "--project", "acme", "--material", "/nonexistent", "--kubectl", "/nonexistent",
      "--openssl", "/nonexistent", "--terraform", "/nonexistent"], "live_refused_in_ci"),
    (["scripts/local-workflow/k8s_certs.py", "delete", "--project", "acme", "--kubectl", "/nonexistent", "--terraform", "/nonexistent"],
     "live_refused_in_ci"),
    (["scripts/local-workflow/k8s_runtime_input.py", "--project", "acme", "--account-id", "444455556666", "--material", "/nonexistent",
      "--selections", "/nonexistent", "--out-dir", "/nonexistent", "--terraform", "/nonexistent"], "live_refused_in_ci"),
    (["scripts/local-workflow/k8s_runtime.py", "status", "--input", "/nonexistent", "--helm", "/nonexistent", "--kubectl", "/nonexistent",
      "--terraform", "/nonexistent"], "live_refused_in_ci"),
    (["scripts/local-workflow/k8s_runtime.py", "receipt", "verify", "--cluster", "--input", "/nonexistent", "--helm", "/nonexistent",
      "--receipt-dir", "/nonexistent", "--expect-manifest-sha256", "0", "--expect-input-sha256", "0", "--kubectl", "/nonexistent",
      "--terraform", "/nonexistent"], "live_refused_in_ci"),
    (["scripts/local-workflow/k8s_runtime.py", "apply", "--input", "/nonexistent"], "operation_not_approved:apply"),
    (["scripts/local-workflow/k8s_runtime.py", "destroy", "--input", "/nonexistent"], "operation_not_approved:destroy"),
    (["scripts/local-workflow/mirror_images.py", "mirror", "--project", "acme", "--account-id", "444455556666", "--aws", "/nonexistent",
      "--skopeo", "/nonexistent"], "live_refused_in_ci"),
]


class SafetyError(Exception):
    pass


def require(condition, message):
    if not condition:
        raise SafetyError(message)


def git(*args, cwd=REPO):
    process = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, check=False)
    require(process.returncode == 0, "git_failed:" + " ".join(args[:2]) + ":" + process.stderr.strip()[:200])
    return process.stdout


def triggers(data):
    # YAML 1.1 reads the bare key "on" as boolean true.
    value = data.get("on", data.get(True))
    if isinstance(value, str):
        return {value: None}
    if isinstance(value, list):
        return {item: None for item in value}
    require(isinstance(value, dict), "workflow_triggers_unreadable")
    return value


EMULATOR_TIMEOUT_CEILINGS = {
    ("aws-emulator-contracts.yml", "static-contracts"): 5,
    ("aws-emulator-rehearsal.yml", "rehearsal"): 30,
    ("aws-emulator-verification.yml", "representative"): 25,
}
TRUSTED_PREMERGE_WORKFLOW = 'name: Integration trusted premerge\non:\n  pull_request_target:\n    branches: ["integration/**"]\n    types: [opened, synchronize, reopened, ready_for_review]\npermissions:\n  contents: read\nconcurrency:\n  group: integration-premerge-${{ github.event.pull_request.number }}\n  cancel-in-progress: false\njobs:\n  trusted-status:\n    name: Trusted premerge publisher\n    runs-on: ubuntu-24.04\n    timeout-minutes: 60\n    permissions:\n      contents: read\n      pull-requests: read\n      actions: read\n      checks: read\n      statuses: write\n    env:\n      PYTHONDONTWRITEBYTECODE: "1"\n    steps:\n      - name: Check out the trusted base only\n        uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1\n        with:\n          ref: ${{ github.event.pull_request.base.sha }}\n          persist-credentials: false\n          submodules: false\n          lfs: false\n      - name: Bind exact HEAD status from trusted readback\n        env:\n          PREMERGE_TOKEN: ${{ github.token }}\n        shell: bash\n        run: |\n          set -euo pipefail\n          python3 scripts/ci/integration_premerge.py\n'


def trusted_premerge_problems(data, text):
    """The only exception to read-only/no target trigger is exact reviewed publisher.
    Comparing parsed YAML and exact source prevents a different privileged command,
    extra step, new environment value, candidate checkout, or extra permission.
    """
    expected = yaml.safe_load(TRUSTED_PREMERGE_WORKFLOW)
    return [] if data == expected and text == TRUSTED_PREMERGE_WORKFLOW else ["integration-premerge.yml:trusted-publisher-exact-contract"]


def local_order(key, steps):
    ids = [step.get("id") for step in steps]
    blocks = [str(step.get("run", "")) for step in steps]
    joined = "\n".join(blocks)
    closure = "python3 scripts/ci/integration_evidence.py closure"
    select = "python3 scripts/ci/impact.py select "
    if (ids[:3] != ["runner_gate", "checkout", "impact"] or joined.count(closure) != 1 or
            closure not in blocks[2] or select not in blocks[2] or
            blocks[2].index(closure) > blocks[2].index(select) or steps[2].get("if")):
        return "local-closure"
    if key in {"plan", "shard_terraform", "shard_registry"}:
        install = 'python3 scripts/ci/integration_provenance.py --install "$provenance_dir"'
        publish = "printf 'binary=%s/bin/terraform"
        if ids.count("terraform") != 1 or joined.count(install) != 1:
            return "local-signature"
        pos = ids.index("terraform")
        source = blocks[pos]
        if (install not in source or publish not in source or source.index(install) > source.index(publish)
                or "certify" not in ids or pos >= ids.index("certify")):
            return "local-signature"
        prefix = "\n".join([*blocks[:pos], source.partition(install)[0]])
        consumers = {"format", "ci_policy", "dev", "integration_contracts", "lane_batch"}
        if (consumers.intersection(ids[:pos]) or
                re.search(r"(?m)^\s*(?:\S*/)?terraform\s+", prefix)):
            return "early-terraform"
    if key == "shard_terraform":
        required = ["dev", "storage_after_first_init", "cognito", "lane_batch", "committed_values",
                    "storage_after_modules", "toolkit", "storage_final", "certify"]
        if [x for x in ids if x in required] != required:
            return "lane-order"
    return None


def check_workflow(name, text, impact_map):
    """Problems in one workflow file (an empty list means it is safe)."""
    problems = []
    for pattern, label in FORBIDDEN_TEXT:
        if name == "integration-premerge.yml" and label in ("github-token", "privileged-trigger"):
            continue  # exact trusted workflow check below, never a general exception
        if pattern.search(text):
            problems.append(name + ":" + label)
    try:
        data = yaml.safe_load(text)
    except yaml.YAMLError:
        return problems + [name + ":unparsable"]
    if not isinstance(data, dict):
        return problems + [name + ":not-a-mapping"]
    if name == "integration-premerge.yml":
        return problems + trusted_premerge_problems(data, text)
    if name == "integration-full-ci.yml":
        if hashlib.sha256(text.encode("utf-8")).hexdigest() != "2f651d1282c930508fc2d038663c25812b43c2b1ebaf108fd78c205eff7fea61":
            problems.append(name + ":full-route-exact-contract")
        return problems
    on = triggers(data)
    if name not in ALLOWED_TRIGGERS:
        problems.append(name + ":unreviewed-workflow")
    elif set(on) != ALLOWED_TRIGGERS[name]:
        problems.append(name + ":triggers:" + ",".join(sorted(map(str, on))))
    if data.get("permissions") != {"contents": "read"}:
        problems.append(name + ":permissions")
    concurrency = data.get("concurrency")
    if (not isinstance(concurrency, dict) or concurrency.get("cancel-in-progress") is not False or not concurrency.get("group")
            or (name in QUEUED and concurrency.get("queue") != "max")):
        problems.append(name + ":concurrency")
    jobs = data.get("jobs") or {}
    if not jobs:
        problems.append(name + ":no-jobs")
    for job_id, job in jobs.items():
        prefix = name + ":" + str(job_id)
        if not isinstance(job, dict):
            problems.append(prefix + ":job-not-mapping")
            continue
        if "permissions" in job:
            problems.append(prefix + ":job-permissions")
        if job.get("runs-on") != "ubuntu-24.04":
            problems.append(prefix + ":runs-on")
        terraform_job = (name, job_id) in {("terraform-offline-ci.yml", "offline-validation"),
                                          ("pr-safety-ci.yml", "shard_terraform")}
        timeout = job.get("timeout-minutes")
        limit = 120 if terraform_job else EMULATOR_TIMEOUT_CEILINGS.get((name, job_id), 60)
        if type(timeout) is not int or not 0 < timeout <= limit or (terraform_job and timeout != 120):
            problems.append(prefix + ":timeout")
        allowed_if = None
        if name == Path(impact_map["pr_safety"]["workflow"]).name:
            if job_id in impact_map.get("shard_partition", {}):
                allowed_if = "${{ contains(fromJSON(needs.plan.outputs.selected_shards), '" + job_id + "') }}"
            elif job_id == impact_map["pr_safety"]["job"]:
                allowed_if = "${{ always() }}"
        if (allowed_if is None and "if" in job) or job.get("if") != allowed_if:
            problems.append(prefix + ":job-level-if")
        if "secrets" in job or "services" in job or "container" in job:
            problems.append(prefix + ":secrets-services-or-container")
        for step in job.get("steps") or []:
            uses = step.get("uses") if isinstance(step, dict) else None
            if uses:
                if not PINNED.match(uses):
                    problems.append(prefix + ":unpinned:" + uses)
                if uses.startswith("actions/checkout@") and (step.get("with") or {}).get("persist-credentials") is not False:
                    problems.append(prefix + ":checkout-persists-credentials")
    full, safety = impact_map["full_ci"], impact_map["pr_safety"]
    if name == Path(full["workflow"]).name:
        job = jobs.get(full["job"]) or {}
        if job.get("name") != full["job_name"] or job.get("timeout-minutes") != full["timeout_minutes"]:
            problems.append(name + ":full-ci-check-name-or-timeout")
        if job.get("env") != EXPECTED_JOB_ENV:
            problems.append(name + ":job-env")
        if "pull_request" in on:
            problems.append(name + ":full-ci-must-not-run-on-pull-request")
        if "workflow_call" not in on or on["workflow_call"] is not None or concurrency.get("group") != "Terraform offline CI":
            problems.append(name + ":full-route-reuse-contract")
        inputs = (on.get("workflow_dispatch") or {}).get("inputs") or {}
        if sorted(inputs) != ["expected_head_sha", "pull_request_number", "reason"] or any(not inputs[key].get("required") for key in inputs):
            problems.append(name + ":dispatch-inputs")
        steps = job.get("steps") or []
        ids = [step.get("id") for step in steps]
        if ids[:3] != ["provider_cache", "checkout", "trigger"] or "python3 scripts/ci/full_ci_trigger.py" not in (steps[2].get("run") or ""):
            problems.append(name + ":trigger-step-must-follow-checkout")
        if (steps[1].get("with") or {}).get("fetch-depth") != 0:
            problems.append(name + ":checkout-fetch-depth")
        if HARD_CODED_COUNT.search(text):
            problems.append(name + ":hard-coded-expected-count (keep counts in tests/expected-counts.json)")
    if name == Path(safety["workflow"]).name:
        job = jobs.get(safety["job"]) or {}
        if job.get("name") != safety["job_name"] or job.get("timeout-minutes") != safety["timeout_minutes"]:
            problems.append(name + ":pr-safety-check-name-or-timeout")
        if job.get("env") != EXPECTED_JOB_ENV:
            problems.append(name + ":job-env")
        from integration_catalog import PHYSICAL, JOB_NAMES
        import pr_safety_workflow
        groups = set(PHYSICAL)
        if text != pr_safety_workflow.generate():
            problems.append(name + ":generated-policy-drift")
        for key, value in jobs.items():
            if not isinstance(value, dict) or key not in JOB_NAMES or value.get("name") != JOB_NAMES[key]:
                problems.append(name + ":job-identity:" + str(key))
                continue
            entries = value.get("steps", [])
            if isinstance(entries, list) and all(isinstance(s, dict) for s in entries):
                failure = local_order(key, entries)
                if failure:
                    problems.append(name + ":" + failure + ":" + key)
            if any("continue-on-error" in s for s in value.get("steps", []) if isinstance(s, dict)):
                problems.append(name + ":masked-outcome")
        if set(jobs) != {"plan", safety["job"], *groups}:
            problems.append(name + ":shard-job-inventory")
        if job.get("needs") != ["plan", *sorted(groups)]:
            problems.append(name + ":aggregate-needs")
        for shard in groups:
            if (jobs.get(shard) or {}).get("needs") != ["plan"]:
                problems.append(name + ":shard-needs:" + shard)
        if (jobs.get("plan") or {}).get("needs") is not None:
            problems.append(name + ":planner-needs")
        if any(item.get("env") != EXPECTED_JOB_ENV for item in jobs.values() if isinstance(item, dict)):
            problems.append(name + ":shard-job-env")
        pull = on.get("pull_request") or {}
        if pull != {"branches": ["main", "integration/**"]}:
            problems.append(name + ":pr-safety-must-run-on-every-pull-request")
    if name in ("pr-safety-ci.yml", "aws-emulator-contracts.yml"):
        for job_id, job in jobs.items():
            entries = job.get("steps", []) if isinstance(job, dict) else []
            if (not isinstance(entries, list) or len(entries) < 2
                    or not all(isinstance(row, dict) and "uses" not in row for row in entries)
                    or entries[1].get("id") != "checkout" or not entries[1].get("run")):
                problems.append(name + ":public-git-only:" + str(job_id))
    if name == "aws-emulator-contracts.yml":
        if hashlib.sha256(text.encode("utf-8")).hexdigest() != "14614756a5634b82536b31c96d7d24283f68965ca3fb03d67d1f6125472162a5":
            problems.append(name + ":offline-contracts-exact-policy")
        if on.get("pull_request") != {"branches": ["main", "integration/**"]} or on.get("push") != {"branches": ["main"]}:
            problems.append(name + ":offline-contracts-triggers")
    if name == "aws-emulator-rehearsal.yml":
        if on.get("workflow_dispatch") != REHEARSAL_DISPATCH:
            problems.append(name + ":rehearsal-dispatch-inputs-changed")
    return problems


def check_workflows(root=REPO):
    impact_map = json.loads((root / "scripts/ci/impact_map.json").read_text(encoding="utf-8"))
    names = sorted(path.name for path in (root / WORKFLOWS).iterdir())
    problems = []
    if names != sorted(ALLOWED_TRIGGERS):
        problems.append("workflow-set:" + ",".join(names))
    if len(ALLOWED_TRIGGERS) > WORKFLOW_BUDGET or len(names) > WORKFLOW_BUDGET:
        problems.append("workflow-budget-exceeded:%d>%d" % (max(len(names), len(ALLOWED_TRIGGERS)), WORKFLOW_BUDGET))
    job_names = {}
    for name in names:
        text = (root / WORKFLOWS / name).read_text(encoding="utf-8")
        problems += check_workflow(name, text, impact_map)
        try:
            for job_id, job in (yaml.safe_load(text).get("jobs") or {}).items():
                label = job.get("name", job_id) if isinstance(job, dict) else job_id
                job_names.setdefault(label, []).append(name)
        except (yaml.YAMLError, AttributeError):
            pass
    for label, owners in job_names.items():
        if len(owners) > 1:
            problems.append("duplicate-check-name:" + label)
    return problems


def scan_text(path, text):
    findings = []
    for number, line in enumerate(text.splitlines(), 1):
        for pattern, label in SECRET_PATTERNS:
            if pattern.search(line):
                findings.append(f"{path}:{number}:{label}")
    return findings


def check_secrets(root=REPO, paths=None):
    tracked = paths if paths is not None else [name for name in git("ls-files", "-z", cwd=root).split("\0") if name]
    findings = []
    for name in tracked:
        if SECRET_NAMES.search(name) and Path(name).name not in SECRET_NAME_ALLOW:
            findings.append(name + ":credential-like-file-name")
        path = root / name
        if not path.is_file():
            continue
        data = path.read_bytes()
        if b"\0" in data[:8192]:
            continue
        findings += scan_text(name, data.decode("utf-8", "replace"))
    return findings


def guard_environment():
    environment = {key: value for key, value in os.environ.items()
                   if not key.startswith(("AWS_", "KUBE")) and key not in ("CI", "GITHUB_ACTIONS")}
    environment.update(CI="true", GITHUB_ACTIONS="true", KUBECONFIG="/dev/null", PYTHONDONTWRITEBYTECODE="1",
                       AWS_SHARED_CREDENTIALS_FILE="/dev/null", AWS_CONFIG_FILE="/dev/null", AWS_EC2_METADATA_DISABLED="true")
    return environment


def check_guards(root=REPO, commands=GUARD_COMMANDS):
    problems = []
    for arguments, expected in commands:
        process = subprocess.run([sys.executable, *arguments], cwd=root, env=guard_environment(), capture_output=True,
                                 text=True, timeout=60, check=False)
        output = process.stdout + process.stderr
        if process.returncode != 1 or ("Refused (" + expected + ")") not in output:
            problems.append(" ".join(arguments[:2]) + ": exit " + str(process.returncode) + ", expected refusal " + expected)
    return problems


TEMPLATE_BLOCK_LINE = re.compile(r"^\$\{[a-z][a-z0-9_]*\}$", re.M)


def syntax_problem(path, data):
    text = data.decode("utf-8")
    if path.endswith(".template.yaml"):
        # A whole-line parameter stands for a block that the renderer inserts with its own indentation.
        text = TEMPLATE_BLOCK_LINE.sub("", text)
    suffix = Path(path).suffix
    if suffix == ".py":
        ast.parse(text, filename=path)
    elif suffix == ".json":
        json.loads(text)
    elif suffix in (".yml", ".yaml"):
        list(yaml.safe_load_all(text))
    elif suffix == ".sh":
        process = subprocess.run(["bash", "-n"], input=text, capture_output=True, text=True, check=False)
        if process.returncode:
            raise ValueError(process.stderr.strip()[:200])


def evidence_problems(base, head, root=REPO):
    """The same rule that writes the run list of the ledger judges every change of the ledger."""
    if not git("diff", "--name-only", "--no-renames", base, head, "--", "docs/evidence", cwd=root):
        return []
    import ledger_run_list
    return ledger_run_list.change(ledger_run_list.files(base, root), ledger_run_list.files(head, root))


def check_changed(base, head, root=REPO):
    problems = []
    names = [name for name in git("diff", "--name-only", "--no-renames", "--diff-filter=d", "-z", base, head, cwd=root).split("\0") if name]
    for name in names:
        data = subprocess.run(["git", "show", head + ":" + name], cwd=root, capture_output=True, check=False).stdout
        if b"\0" in data[:8192]:
            continue
        try:
            syntax_problem(name, data)
        except (SyntaxError, ValueError, UnicodeDecodeError, yaml.YAMLError) as error:
            problems.append(name + ":syntax:" + str(error).splitlines()[0][:160])
    check = subprocess.run(["git", "diff", "--check", base, head], cwd=root, capture_output=True, text=True, check=False)
    if check.returncode:
        problems += ["whitespace:" + line for line in check.stdout.splitlines()[:20]]
    return problems + evidence_problems(base, head, root), len(names)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("workflows", "secrets", "guards"):
        commands.add_parser(name)
    changed = commands.add_parser("changed")
    changed.add_argument("--base", required=True)
    changed.add_argument("--head", required=True)
    args = parser.parse_args(argv)
    if args.command == "workflows":
        problems, detail = check_workflows(), {"workflows": len(ALLOWED_TRIGGERS)}
    elif args.command == "secrets":
        problems = check_secrets()
        detail = {"tracked_files_scanned": len([name for name in git("ls-files", "-z").split("\0") if name])}
    elif args.command == "guards":
        problems, detail = check_guards(), {"refusals_verified": len(GUARD_COMMANDS)}
    else:
        problems, count = check_changed(args.base, args.head)
        detail = {"changed_files_parsed": count}
    if problems:
        print("PR Safety " + args.command + " check failed closed:", file=sys.stderr)
        for problem in problems:
            print("  " + problem, file=sys.stderr)
        return 1
    print(json.dumps({"status": "passed", "check": args.command, **detail}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
