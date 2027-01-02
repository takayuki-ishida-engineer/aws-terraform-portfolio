# CI policy tooling — PR Safety CI and Full CI (Owner decision 2026-11-23)

## CI-PERF-02 candidate and acceptance evidence

PR Safety keeps its protected check name. On a FULL run, the planner checks
changed files once, authenticates Terraform and runs format and hygiene before
five bounded jobs. The contracts job runs the CI policy. Each runner checks its own checkout and
closure. The aggregate independently reconstructs the plan, rejects unexpected
outcomes and accounts for 45 logical checks. The separate Offline Contracts
run remains mandatory. IMPACT uses the same jobs and runs only the selected
steps. Direct Full and its integration wrapper retain their own job layouts.

The generated workflow and terraform_lane_tasks.sh share the same source in
terraform-offline-ci.yml. Use the generator's paired write/check operations
only within their authorized stages. The lane runner performs 19 serial
preparations after DEV and Cognito. Both lanes meet before Lambda initialization.
The second lane resumes after that initialization succeeds. Both lanes must
finish before committed values, the 22/22/1 storage assertion and toolkit.
A missing receipt, orphan, masked failure or unsafe launch stops acceptance.
Never retry with a smaller test set or reduce the existing runtime guards.

Each of the two validation lanes owns specific configurations, locks and
outputs. DEV and Cognito are prepared ahead of them. Only the Lambda step
initializes a provider in the parallel stage, while the other lane is idle.
The runner binds handoffs to the producing file and uses private directories
for the artifact and HTTP fixtures. These same-user checks do not sandbox
untrusted code. Inspect failure records by task and phase. The original exit
code, trap exit, signal and receipt status are separate. Do not forward raw
child output. Check the independent PR and Offline Contracts run and suite
identities. If both run and check associations are empty, keep the subject
unverified. A workflow-changing PR requires separate protected readback of
the merge parents, tree and aggregate log on the exact attempt.

Measure actual runs without a pre-run forecast. Distinguish runner admission,
concurrent work and critical-path delays. Measure from
the earlier required run creation to the later successful completion and
also record PR Safety separately. Twenty minutes is an optimization target.
Exceeding it alone never fails a check, blocks merge or triggers a retry.
Three normal HEADs are descriptive evidence only. Timing-only gaps leave
the performance result unknown. Missing required tests or proof still block
acceptance. No measurement-only run is permitted.

For a defect, stop and retain the original failure evidence. Keep main intact
before merge. A post-merge correction or revert must update the generator,
both outputs, verifier and qualified closure together, with independent
review, required CI and the usual protected merge procedure.

## Admission of one later pull request, and shorter FULL runs (2026-12-28)

**Owner admission** (`owner_admission.py`). Protected main can hold one `owner_admission`
record in `integration_contract.json`. The Owner grants it by merging the pull request that
adds it, so no pull request admits itself. The record names one pull request and head branch,
has an expiry of at most 14 days, and allows only these two things:

- an edit of the two Writer files, from and to the exact Git blobs in the record;
- more than 300 changed files, but then every Full CI step runs.

The admitted pull request must remove the record. A Writer edit also raises the epoch by one
and appends the used record to `consumed`, and each later run replays that history. A wrong
pull request, branch, actor, blob or date, a second use, or a missing changed file is refused.
The record replaces none of the other checks, and it is not a review.

**Repeated provider schemas** (`plan_events.py`). `terraform test -json -verbose` prints the
whole AWS provider schema (about 20 MB) in every `test_plan` event, and the checkers spent
most of their time parsing the copies. The filter passes the first copy of each schema and
replaces later byte-identical copies with `null`. All plans, outcomes and diagnostics stay.

**Runtime tests on two runners.** `kubernetes_runtime_plan` runs the plan and receipt suites.
`kubernetes_runtime_apply` runs the status and apply suites and installs the pinned Helm
itself. The second step has its own job (`shard_runtime_apply`).

**Registered fixtures in parallel.** `integration_contracts` unpacks the pinned provider once
and runs at most four Terraform fixtures at a time, each in its own process, data directory
and settings. The archive, every unpacked byte and the Terraform binary are checked per fixture.

## One job layout and a FULL request in the pull request (2027-01-02)

**One layout for both modes.** IMPACT and FULL use the same five jobs. `ci_policy` always runs in
`shard_contracts`, next to the Terraform job instead of before it. An IMPACT run no longer runs
`ci_policy`, the runtime steps and `integration_contracts` one after the other in the Terraform job.
Every step, the 45 logical checks and the aggregate stay the same, and a failed `ci_policy` still
fails the required check.

**Lane balance.** Lane A now also runs `cloudwatch_logs` before Lambda, and `tfstate`, `registry`
and `developer_access` after it. With the step times of two earlier runs, the batch ends 76 to 103
seconds sooner. This is a calculation, not a measured run.

**Terraform fixtures.** The registered PROD fixtures run Terraform and its provider for two to ten
seconds each. Both run with `GOGC=off` and `GOMEMLIMIT=1GiB`, so they seldom collect garbage.
56 fixtures took 112 instead of 150 seconds on four CPUs, with the same results.

**FULL request.** The Owner can ask for FULL mode with one line in the text of the Owner's own pull
request to `main`, before the push that starts the run:

    Full-CI: owner-milestone

The reasons are those of the Full CI dispatch. PR Safety then runs in FULL mode at once, so a
documentation milestone needs no separate dispatch. The line can only add checks. An unknown reason
or a second line stops the run. The line of another author is ignored.

## CI-PERF-03 impact analysis and timing

The planner reuses Python syntax facts by path and complete source text
within one process (256 entries). Workflow YAML uses the complete text
(8 entries) and callers receive deep copies. Inputs over 192 Ki characters
follow the uncached path. Every distinct tree resolves its own imports,
relative packages and path literals, even when two overlays have the same
revision. The planner never caches selections, approvals or test results.
There is no shared storage or cross-run reuse.

For the next authorized FULL run compare the plan job, CI policy unit and
integration suite timings, and end-to-end duration with run 50575347029.
Check counts, mutations, logical coverage and both required runs first.
Use the Terraform job's CI_LANE_READY_NS value with CI_LANE_END timestamps
to separate the wait for both lanes, the time from Lambda start to observed
readiness, and the delay until eks_platform starts. The timestamp records
the parent's observation on the runner's monotonic clock. It is diagnostic
only. The local receipt, barrier checks and job gates remain authoritative.

## Historical integration baseline (MASTER POLICY v18.0)

PR #128 merged as `87b4a6c2a986ebcf27c221e5df2390d2b4e0aba1`. PR Safety CI
47427685490 passed in FULL mode on tested tree
`107729a67799aba5440c30c6dfe13ed71ba8af34`. At that revision the generated workflow had
plan, contracts, Terraform and aggregate jobs. A normal PR uses the checked-in
impact/full selection and protected-main required check. Do not reduce coverage,
change triggers, bypass checks or dispatch duplicate Full CI just for evidence.

The only new v18.0 timeout policy exceptions are:

| Workflow | Job | Timeout |
| --- | --- | --- |
| `terraform-offline-ci.yml` | `offline-validation` | 120 minutes |
| `pr-safety-ci.yml` | `shard_terraform` | 120 minutes |

PR #127 records these two changes. Other jobs keep their existing approved
ceilings (normally 60 minutes); no general increase is authorized. The original
approval text has not been fully reconciled; v18.0 records the forward policy.
The current YAML, generator and safety checks remain unchanged by this document.

The [FU inventory](main_fu_draft_inventory.json) contains 27 FU rows, 283 unique
verification IDs (27 catalog / 256 individual) and 85 pinned test sources (23
Python / 62 Terraform fixture files). It is not live qualification. The 162
fragments retain their recorded draft/authority labels. The
[permanent registry](main_fu_registry.py) checks the first-parent acceptance
commit against the exact registered delta, acceptance time and frozen inventory.
The consumed anchor's expiry is not a new expiry of permanent registration.
This route has been source-reviewed; subsequent-PR execution is not independently
qualified yet. Do not extend the anchor or change its records for documentation.

The policy is in [AGENTS.md](../../AGENTS.md#ci-execution-policy-owner-decision-2026-11-23)
and the [verification policy](../../docs/portfolio-verification-policy.md).
The technical history below retains earlier CI configurations, timeout statements,
status, counts and qualification proposals. Those dated claims are not current
workflow topology, active execution authority or completion requirements. Retain
all applicable safety, identity, test and isolation contracts. Only the current
checked-in workflows may determine applicable checks. No real AWS/EKS access,
State operation or additional cost is permitted.

| File | Purpose |
| --- | --- |
| `impact_map.json` | Step classes, prerequisites, configurations, explicit rules, high-risk paths and content rules |
| `expected_counts.py` | Loads and validates the reviewed expected counts (`load(suite)`); its `SCHEMA` fixes every suite and key |
| `../../tests/expected-counts.json` | The reviewed expected test, mutation and evidence counts (data, not CI logic) |
| `impact.py` | Maps changed files to Full CI steps (`select`), checks the map and that every tracked file maps (`check`), explains one path (`explain`), verifies step outcomes (`verify`) |
| `pr_safety_workflow.py` | Generates `.github/workflows/pr-safety-ci.yml` from Full CI (`--write`), and fails when the committed file is stale (`--check`) |
| `full_ci_trigger.py` | First Full CI step after checkout: refuses any trigger except a high-risk pull request or an Owner milestone dispatch for an exact HEAD |
| `merge_check.py` | Post-merge tree check: squash parent is the reviewed base and the squash tree equals the tree CI verified |
| `safety_checks.py` | `workflows`, `secrets`, `guards` (always-on) and `changed` (syntax and `git diff --check` of the changed files) |
| `owner_admission.py` | Single-use, expiring admission of one later pull request (Writer blobs, changed-file ceiling) |
| `plan_events.py` | Replaces repeated provider schemas in recorded Terraform test events with `null` |
| `test_ci.py` | 75 unit and negative tests and 100 source mutations, run in the `ci_policy` step |
| `runtime_test_runner.py` | Adopted CI-PERF-01B runner (OD-PERF-02): bounded Linux fork-per-task execution of offline receipt/apply tests |

## Adopted runtime test runner (CI-PERF-01B, OD-PERF-02)

The Owner formally adopted this runner with OD-PERF-02-A to F (MASTER_POLICY §12.5.1,
Appendix B), after PR #104 was reviewed, passed the required CI and Full CI on its
exact HEAD and was squash merged and verified. Plan and status remain serial. Receipt
and apply run real unittest TestCases, preserving 144/382 and 58/163 reviewed
test/mutation counts respectively. The 113 destroy-engine and 163 apply mutations use
per-ID tasks inside their original aggregate TestCase. The other mutation loops stay
serial internally. Explicit normal-code scenario witnesses cover 125 scenarios; the
three RC-2 and two previously uncovered apply scenarios run their normal-code
baseline before mutation. A baseline/fixture/assembly failure or crash is never
accepted as detection. The structured per-ID results must match inventory.

Use the pinned Helm binary and the same credential-free environment as Full CI:
`KUBECONFIG=/dev/null`, `PYTHONDONTWRITEBYTECODE=1`,
`AWS_EC2_METADATA_DISABLED=true`, `AWS_SHARED_CREDENTIALS_FILE=/dev/null`, and
`AWS_CONFIG_FILE=/dev/null`. Do not pass actual credentials. The command line
defaults to one worker (`--workers 1`, serial); `--workers 2`, `--workers 4` and
`--workers auto` (resource-bounded, maximum four) run in parallel. Full CI uses
`--workers auto`. Explicit requests over the detected CPU/memory budget fail; no
silent fallback. Compare complete evidence logs using
`runtime_test_runner.py --compare SERIAL_JSONL PARALLEL_JSONL`.

**Evidence identifier.** Each evidence log starts with the header
`{"runtime_runner": "candidate", ...}`. `candidate` is a stable evidence-format
identifier that `read_evidence` and the tests require; it is kept unchanged so the
reviewed format stays valid, and it does not mean the runner is still a candidate.

**Clean descriptor boundary.** A hosted step shell can hold an inherited descriptor
that is not close-on-exec (PR #104 failed with `unexpected_parent_descriptor:142`).
The coordinator therefore never starts in the step's own process: `--workers N`
relaunches itself through `clean_exec()` (a fresh `subprocess` with `close_fds=True`,
keeping only stdin, stdout and stderr), and the `ci_policy` step runs `test_ci.py`
through `runtime_test_runner.py --clean-python-stdin`. Only the new child loses the
inherited descriptors; the launcher closes nothing of its own. SIGINT/SIGTERM are
forwarded, and the child's exit code or terminating signal is propagated (SIGKILL
included; a terminating signal blocked in the launcher is unblocked first; an
unpropagatable signal yields 128 + signum, never success), so `pipefail` still applies. The strict `check_parent()` guard is unchanged: a descriptor
opened inside the coordinator is still refused, and no descriptor number is allowlisted.

Each task gets a fresh process, separate HOME/TMPDIR, no inherited unexpected
file descriptors or threads, a private process group, bounded deadlines and cleanup.
The existing Helm cache is prepared once in the isolated parent. Child mutable state
is not shared. Result completeness, exit status, unittest lifecycle, baseline witnesses,
and missing/duplicate/unknown IDs fail closed. The Runner change selects the runtime
steps and requires Full CI. Each runtime suite count is explicitly loaded in the
step that runs it (`--suite receipt` or `--suite apply`) and bound to the validated runner evidence. Failure diagnostics retain task ID,
exception category and repository source frames on stderr, never raw worker output,
exception messages, source text or locals. The generated PR Safety workflow must
match the generator.

In this historical performance adoption, the 60-minute Full CI hard timeout,
the standard runner, the cache policy and Production Receipt and Journal replay
remained unchanged. See the current timeout exceptions above. Accepted residual risks
(OD-PERF-02-C): no direct test of the 64 KiB diagnostic limit; a malformed diagnostic
can be reported before the original failure (still fail-closed); the resource type of
the inherited descriptor 142 is unknown; hosted runner performance varies; the
underlying Receipt/Journal replay cost and the status subprocess cost are residual
performance issues outside this scope, not an authorization to relax safety
validation. Any further performance change is a new task under MASTER_POLICY
§12.2–12.7 with its own Owner approval and Full CI.

History (records only): under OD-PERF-01 the Owner approved implementation and
evaluation of this runner as a candidate, not final adoption; it was not to be merged
before independent review, exact pre-commit local verification, serial/parallel
equivalence, measured resource/performance evidence, required CI and a separate Owner
adoption and merge approval. PR #104's first CI failed on the inherited descriptor 142
(runs 45516671772 and 45516671756); the clean descriptor boundary above corrected it.
The exact HEAD `bd707b1` then passed PR Safety CI 45525300626, Offline Contracts
45525300472 and Full CI 45525299922 (28m18s, runtime step 461 s), all attempt 1, and
OD-PERF-02 adopted the runner.

## PR Safety CI

Historical single-job description. The current sharded design and limited
120-minute Terraform exception are described above. Check name: **`PR Safety CI`**.
Keep the credential-free job environment, least privilege, and required checks.
Historical steps:

1. Checkout of the pull request merge commit with full history.
2. **Impact** (`impact.py select`): verifies that the checkout is the merge commit whose
   second parent is the event's exact HEAD, diffs it against its first parent (the
   current `main`), maps every changed file and writes the mapping to the job summary.
3. **Changed files** (`safety_checks.py changed`): Python, JSON, YAML and shell files parse;
   `git diff --check` finds no whitespace error.
4. The Full CI steps, copied byte for byte. Always-on: `provider_cache`,
   `disk_cleanup` (self-conditional), `storage_after_cleanup`, `terraform`, `format`
   (`terraform fmt -check -recursive`), `hygiene`, `ci_policy`, `storage_final`.
   Selectable steps run only when selected. Full-CI-only steps are not copied:
   `checkout`, `trigger`, `storage_after_modules` (the twenty-two-configuration
   provider-sharing contract) and `summary`.
5. The four offline-contracts steps, selectable.
6. **Verify**: exactly the selected and always-on steps succeeded and every other copied
   step was skipped (`impact.py verify` over `toJSON(steps)`).

`ci_policy` runs `test_ci.py` (24 → 31 → 65 → 72 → 73 → 74 tests and 47 → 73 → 90 → 97 → 100 mutations, pinned in `tests/expected-counts.json`),
`pr_safety_workflow.py --check`, `impact.py check`, and `safety_checks.py workflows`,
`secrets` and `guards`:

- **workflows** (historical rule description): read-only token; no `secrets.` context,
  `GITHUB_TOKEN`, OIDC, cloud credentials, privileged triggers, caches, artifacts,
  registry logins or pushes; SHA-pinned actions; `ubuntu-24.04` only; the current
  job-specific timeout rules are described above; no job-level `if`;
  never-cancelling concurrency; checkout without persisted
  credentials; exactly the allowed triggers per workflow; the Emulator rehearsal
  trigger paths unchanged; the Full CI and PR Safety CI check names, timeouts and
  environment fixed; Full CI's high-risk paths equal to the map; the trigger step
  right after checkout.
- **secrets**: no tracked file holds an AWS access key ID, an AWS secret access key
  value, a private key, a GitHub, Slack, Anthropic or Google token, and no
  credential-like file name (`.env`, `*.pem`, `id_rsa`, `credentials`, kubeconfig and
  the like) is tracked.
- **guards**: fifteen real AWS/EKS entry points (`run.py` plan/apply/destroy,
  `handoff.py`, `eks_tunnel.py`, `empty_bucket.py`, `k8s_certs.py` register/delete,
  `k8s_runtime_input.py`, `k8s_runtime.py` status/receipt verify/apply/destroy and
  `mirror_images.py mirror`) must exit 1 with their exact refusal under CI markers.

## Expected counts (data, not workflow)

Every pinned count (native tests, plans, negative cases, mutations, evidence faults,
unittest totals) lives in [`tests/expected-counts.json`](../../tests/expected-counts.json).
Full CI steps, and therefore the PR Safety CI copies of them, read it with
`load("<suite>")`; the comparisons, statuses, evidence types and structural contracts
(the plan stages, the 22-configuration provider sharing, image lock purposes, the
runtime contract version) stay in the workflow. `safety_checks.py workflows` refuses
a hard-coded count in the Full CI workflow.

- **Same values in both CIs**: PR Safety CI copies the Full CI steps byte for byte.
- **A changed value runs its tests**: the impact step diffs the file against the base
  branch and selects exactly the steps that `load()` each changed suite (for example
  `k8s_runtime_apply_tests` selects the Kubernetes runtime steps). The file is never a
  whole-file input of every step.
- **Fail closed** (`expected_counts.py`): missing or unknown suites or keys, values that
  are not positive integers (booleans, strings, floats, zero), unknown top-level fields,
  a deleted file, and malformed `approved_reductions` records. Every `SCHEMA` suite
  must be loaded by a step and every loaded suite must exist.
- **Decreases**: a value lower than on the base branch fails PR Safety CI unless
  `approved_reductions` holds `{suite, key, from, to, reason}` for it. A recorded
  decrease is high-risk (`expected-count-reduction`): the Owner dispatches Full CI and
  the reviewer confirms the reason.
- **Never generated**: values are reviewed expectations, updated by hand with the tests
  they count; they are never copied from a run's observed counts.

A normal count update (G9, D19, Fake-only Destroy tests added to the existing suites,
receipt or certificate tests) therefore changes only `tests/expected-counts.json` and
the tests: no workflow change and no automatic Full CI. Adding a suite or key, or a new
test module with its own step, is a CI change (`expected_counts.py`, the workflow): high-risk.

### Extending for new Roots and Modules (Codex)

A new configuration needs, in one pull request (a CI change, so Full CI runs on it):

1. its Full CI step, which loads its counts with `load("<suite>")` instead of literals;
2. the suite in `expected_counts.SCHEMA` and its values in `tests/expected-counts.json`;
3. the step in `steps.selectable`, its configuration in `configurations` (and
   prerequisites if it reads another step's output);
4. `python3 scripts/ci/pr_safety_workflow.py --write` and `python3 scripts/ci/impact.py check`
   (which also lists any new security-boundary Terraform file for the path filter);
5. the twenty-two-configuration provider-sharing list in the Full CI measurement step.

Later count changes in that configuration are data-only, like the Kubernetes suites.

## The impact map

A changed file selects steps through four sources, all printed per file:

1. **Configuration.** A file in a registered Terraform configuration (22 fixed configurations plus explicitly planned configurations when present) selects that
   configuration's steps (Markdown excluded). A Terraform-relevant file (not `tests/`,
   `*.tftest.hcl` or Markdown) also selects every configuration that sources it,
   transitively, through module `source` and test `module { source }` blocks.
2. **Step inputs.** Paths a step names in its commands (relative to its working
   directory or `$GITHUB_WORKSPACE`), the Python it runs or imports and, transitively,
   what that Python imports or names by literal path. Imports match every tracked
   module of that name; a literal naming one `.py` file is followed; other files and
   directories named by a literal are inputs but not followed. A directory a step
   runs in (`cd`) is an input and its Python checkers are followed.
3. **Explicit rules** (`rules`), for dependencies that are not visible in code.
4. **Changed step definitions**: a Full CI or offline-contracts step whose text differs
   from the base workflow is selected.

Prerequisites (`prerequisites`) and companions (`companions`) are added, in Full CI
order. Over-approximation is deliberate: when in doubt a step runs.

| Configuration | Steps | Sourced by (adds those steps) |
| --- | --- | --- |
| `infra/services/dev/ca-central-1/serverless-api` | dev, root_integration, committed_values | - |
| `infra/services/dev/ca-central-1/network` | network, committed_values | - |
| `infra/services/dev/ca-central-1/platform` | platform, committed_values | - |
| `infra/services/dev/ca-central-1/api` | api, rest_core, committed_values | - |
| `infra/services/dev/ca-central-1/tfstate` | tfstate, committed_values | - |
| `infra/services/dev/ca-central-1/registry` | registry, committed_values | - |
| `infra/services/dev/ca-central-1/developer-access` | developer_access, committed_values | - |
| `infra/modules/eks_platform` | eks_platform | `platform` |
| `infra/modules/private_ingress` | private_ingress | `platform` |
| `infra/modules/vpc` | vpc | `network` |
| `infra/modules/secrets_manager` | secrets | `serverless-api` |
| `infra/modules/iam_account_policies` | account_policies, reference, toolkit | `iam_access` (test source) |
| `infra/modules/iam_access` | iam, reference, self_tests, toolkit | - |
| `infra/modules/cloudwatch_logs` | cloudwatch_logs | - |
| `infra/modules/lambda_workload` | lambda_workload | `serverless-api` |
| `infra/modules/s3_artifact_bucket` | artifact_bucket | `serverless-api` |
| `infra/modules/api_gateway_http` | http_api, r1_r2_guards | `serverless-api` |
| `infra/modules/cognito_auth` | cognito | `api` |
| `infra/modules/api_gateway_rest` | rest_core | `api` |
| `infra/modules/tfstate_bucket` | tfstate | `tfstate` |
| `infra/modules/ecr_repository` | registry | `registry` |
| `infra/modules/developer_access` | developer_access | `developer-access` |

| Rule | Paths | Steps |
| --- | --- | --- |
| kubernetes-runtime | `kubernetes/**` except Markdown | kubernetes_runtime, kubernetes_runtime_plan, kubernetes_runtime_apply |
| ci-tooling | `scripts/ci/**`, Full CI and PR Safety workflows | always-on `ci_policy` (plus changed step definitions) |
| runtime-test-runner | `scripts/ci/runtime_test_runner.py` | kubernetes_runtime_plan (and its prerequisite), kubernetes_runtime_apply |
| emulator-workflows | `.github/workflows/aws-emulator-*.yml` | emulator contracts (unit, rehearsal gate) |
| emulator-tooling | `scripts/emulator-{verification,rehearsal,evidence}/**`, `docs/evidence/**` | all four emulator contracts steps |
| repository-hygiene | `scripts/repository-hygiene/**` | always-on `hygiene` |
| gitignore | `.gitignore` | committed_values |
| terraform-testing | `scripts/terraform-testing/**` | root_integration, network, platform, tfstate, registry, developer_access |
| documentation | `**/*.md`, `.gitattributes`, `.editorconfig`, `**/.gitkeep`, except `CLAUDE.md` and `.claude/**` | always-on only, unless a test reads the file |
| claude-code-harness | the seven exact Claude Code harness files (below) | always-on `ci_policy`; high-risk |

Prerequisites: `root_integration` and `storage_after_first_init` need `dev`;
`reference` and `toolkit` need `iam` and `account_policies`; `lambda_workload` needs
`reference`; `rest_core` needs `api`; `kubernetes_runtime_plan` needs
`kubernetes_runtime`; `committed_values` needs the seven DEV root steps.

**Fail closed.** The impact step fails when a changed file maps to nothing, when more
than 300 files changed (GitHub path filters evaluate at most 300, so Full CI's
high-risk trigger would be unreliable: split the pull request), when the checkout is
not the expected merge commit, when a workflow or Python file cannot be parsed, when a
module source is not a local configuration (registry, Git or other sources), and when
the map does not match the workflows (unclassified or unknown step, prerequisite out of
order, configuration set changed, contracts steps renamed). `impact.py check` also
requires every tracked file to map and every selectable step to be reachable.

To add a new configuration, module or script: add its Full CI step, classify the step
in `steps`, add the configuration or a rule, run `pr_safety_workflow.py --write` and
`impact.py check`. That is a CI change (high-risk), so Full CI runs on the pull request.

```bash
python3 scripts/ci/impact.py explain infra/modules/vpc/main.tf
```

```bash
python3 scripts/ci/impact.py select --base origin/main --head HEAD --report /tmp/impact.json
```

### Claude Code harness (GOV-CLAUDE-HARNESS-01, OD-GOV-CLAUDE-HARNESS-02)

The rule `claude-code-harness` maps exactly seven files: `CLAUDE.md`,
`.claude/settings.json`, `.claude/hooks/pre_tool_guard.py`,
`.claude/skills/verify-change/SKILL.md`, `.claude/skills/evidence-package/SKILL.md`,
`.claude/agents/code-reviewer.md` and `.claude/agents/security-reviewer.md`. The
documentation rule excludes `CLAUDE.md` and `.claude/**`, so any other `.claude` file
stays unmapped and fails closed until it is mapped explicitly. The high-risk category
`claude-code-harness` (`CLAUDE.md`, `.claude/**`) is in Full CI's path filter, so every
harness change starts Full CI automatically. No infrastructure step is selected.

`test_ci.py` covers the harness statically: the mapping and high-risk category, the
path filter, the settings (effort, deny rules, hook wiring with `onFailure: block`),
the read-only subagent tool lists, and the guard's decisions on frozen, inert synthetic
inputs (`GUARD_FIXTURES`, digest-pinned) plus its `--self-test`. This proves the files
and the guard logic only. Whether Claude Code on the Web loads and enforces them is
runtime behaviour, verified separately in a fresh session; CI never runs Claude Code.

## High-risk determination and merge approval

- inside PR Safety CI in FULL mode (OD-CI-CONS-01): on a pull request that changes a
  high-risk path (CI, credential prevention, IAM, RBAC and the Kubernetes supply chain,
  security boundaries, provider, State, backend or account settings, and every
  Terraform file that declares a security-boundary resource; `high_risk` in the map)
  or security-sensitive lines, PR Safety CI runs every selectable and FULL-mode step in
  the required check, and the Full CI workflow is not started by `pull_request`;

- **PR Safety CI PASS**: PR Safety CI completed successfully on the exact pull request
  HEAD. In IMPACT mode it is never reported as Full CI PASS. In FULL mode (the aggregate
  verified mode FULL, attempt 1) it is the Full CI PASS for that change (OD-CI-CONS-01);
  report the run ID, attempt and mode.

- PR Safety CI prints a Full CI verdict: NOT REQUIRED (IMPACT mode), REQUIRED - FULL
  MODE - HIGH-RISK PATHS, or REQUIRED - FULL MODE - SECURITY-SENSITIVE LINES
  (security-sensitive Terraform lines, real-operation guard lines or a recorded count
  decrease). Both REQUIRED verdicts run Full CI inside that PR Safety CI run
  (OD-CI-CONS-01). Fake-only implementation and count increases are NOT REQUIRED.

Sources of high risk:

1. **Paths** (`high_risk`, equal to Full CI's `paths`): CI and its tooling, credential
   prevention, IAM modules and `iam.tf`/`policies.tf`, the Kubernetes tree (RBAC and
   supply chain), `access.tf`, `security.tf`, `preflight.py`, provider, version, backend,
   lock and example files.
2. **Terraform content** (`terraform-security-boundary`): every Terraform file that
   declares a security-boundary resource or data source (IAM and SSO, security groups,
   VPC, subnets, routes, gateways and endpoints, load balancers, S3 bucket policy, public
   access block, encryption and versioning, KMS, Secrets Manager, EKS cluster and access,
   Lambda permissions, authorizers, Cognito, ECR, SSM) or a provider or backend block.
   `impact.py check` keeps the list equal to the files' actual content, so a new such
   resource in an unlisted file fails until the list (and the path filter) is updated.
   This covers, for example, `developer_access/main.tf` (IAM role, trust, security group),
   `tfstate_bucket/main.tf` (State bucket policy, public access block) and `vpc/routing.tf`.
3. **Changed Terraform lines** in other `infra/**` Terraform and tfvars files (tests
   excluded) that mention CIDRs, principals, policies, KMS, public access, encryption,
   ports, ingress or egress, IAM, TLS, secrets or deletion protection.
4. **Changed real-operation guard lines** in `scripts/local-workflow/*.py` (tests
   excluded): the CI and cloud-session refusals, operation gates, and any process,
   socket or HTTP call or `aws`, `kubectl`, `skopeo`, `terraform`, `helm` or `openssl`
   invocation. Fake-only engine logic and tests that touch none of these are normal
   changes and need no Full CI.
5. **Recorded expected-count decreases.**

Only sources 1 and 2 start Full CI by themselves. For 3 to 5 the verdict says OWNER
DISPATCH NEEDED: the reviewer must not approve and the Owner must not merge on PR
Safety CI PASS alone. The reviewer or the Owner may also designate any other change
for Full CI.

## Full CI

Workflow `Terraform offline CI`, check name **`Credential-free Terraform validation`**.
The following trigger description is historical; use the current checked-in YAML
and impact selection. The two current timeout exceptions are stated above.
Every applicable check and pinned count remains required. Historical triggers:

- `pull_request` to `main` changing a high-risk path (`high_risk` in the map, equal to
  the workflow's `paths`): `.github/**`, `scripts/ci/**`,
  `scripts/repository-hygiene/**`, `.gitignore`, the IAM modules, `infra/**/iam.tf`,
  `infra/**/policies.tf`, `scripts/aws-policy-validation/**`, `kubernetes/**`,
  `infra/**/access.tf`, `infra/**/security.tf`, `scripts/local-workflow/preflight.py`,
  `infra/**/providers.tf`, `infra/**/versions.tf`, `infra/**/backend.tf`,
  `infra/**/.terraform.lock.hcl`, `infra/**/*.example`, and every Terraform file listed in
  `terraform-security-boundary` (see below).
- `workflow_dispatch` by the Owner for a milestone: Actions → Terraform offline CI →
  Run workflow, **branch = the pull request branch**, `pull_request_number`,
  `expected_head_sha` = the exact 40-hex HEAD of that branch, `reason` =
  `owner-milestone`, `claude-final-task`, `codex-root-completion` or
  `high-risk-change`. The run's check attaches to that HEAD on the pull request.

The `trigger` step refuses a push or any other event; a dispatch by someone other
than the Owner (actor and triggering actor); a dispatch on `main` or a tag; an
expected SHA that is not the dispatched commit; a branch that does not contain the
current `main` (update it, then dispatch for the new HEAD); and a pull request run whose
merge commit lacks the event HEAD.

For a dispatch it also binds the pull request number through the public, read-only
GitHub REST API without a token: the pull request must exist, be open, target `main`
in this repository, and have the dispatched branch and the exact HEAD; any mismatch
refuses the run. If the API cannot answer (rate limit or network), the record says
`NOT_VERIFIED_BY_WORKFLOW` and the reviewer and the Owner must match the pull request,
branch, HEAD and base on GitHub themselves; the workflow never claims it checked.
The record (event, pull request, HEAD, base `main`, `tested_tree`, `evidence`,
`pull_request_binding`) is in the job summary and is printed again as "Full CI
evidence" by the Summarize step.

Migration note: GitHub offers `workflow_dispatch` only once the workflow file on the
default branch declares it. Until this change is merged, Full CI runs through the
path filter (this change touches `.github/**`). A label trigger was not used: labels
persist across pushes, `labeled` runs test the merge ref, and anyone with triage
rights can add one.

### Time optimization

Measured on main run 45271363139 (26 min 08 s): the allowlisted disk cleanup took
2 min 53 s, while the job used under 2 GB (one shared 0.8 GB provider binary; 114 GB
available at completion). The cleanup now runs only below 20 GiB available, and every
checkpoint still measures the disk. The 22 baseline configurations were initialized exactly once
in their own steps, each reusing the job-local provider cache (about 0.6 s per init
with the cache). The remaining extra initializations are separate temporary working
directories, not the same configuration: the seven committed-values copies, which
initialize the local backend that the preflight and backend examples need, and the
Cognito root-rejection copy. They stay. The Kubernetes runtime step (5 min 25 s) is
dominated by its pinned mutation suites (apply 163, status 32, receipt 58, plan 39),
which stay unchanged. No matrix, parallel jobs, persistent cache or paid runner.

## Merge procedure

Before an Owner-approved squash merge: the pull request HEAD equals the reviewed SHA,
base `main` is unchanged since review, PR Safety CI succeeded on that HEAD, the
verdict line is honored (Full CI PASS on that exact HEAD where required), and the
verified tree is taken from the run record: Full CI's `tested_tree` and `evidence`, or
PR Safety CI's `tested_tree` (verify step log and job summary; evidence
`pull_request`). After the merge:

```bash
git fetch origin main
```

```bash
python3 scripts/ci/merge_check.py --squash <new main SHA> --reviewed-head <reviewed PR HEAD> --base <reviewed base main SHA> --verified-tree <tested_tree> --evidence pull_request
```

It passes only if the squash commit's single parent is the reviewed base, its tree
equals the tree CI verified, and that tree belongs to the reviewed HEAD: the merge of
that HEAD into that base for `pull_request` evidence, or the HEAD's own tree (with
the base as its ancestor) for `dispatch` evidence. A recomputed merge tree alone is
never accepted. On a mismatch, stop and investigate; no further merge until resolved.
Full CI is not re-run on main. If `main` moved after the run, the verified tree no
longer matches: update the branch and run CI again. For automated dependency drafts, close and start a fresh authorized round instead, as described below.

## Branch protection migration

Only the Owner changes Branch Protection, after independent review of this change, and
never through an admin bypass, a force merge or disabling protection.

1. Wait until PR Safety CI has completed on this pull request (GitHub lists only check
   names seen recently).
2. Settings → Branches (or Rules → Rulesets) → the `main` rule → Require status checks:
   **add `PR Safety CI`** (source GitHub Actions). Save.
3. Confirm `PR Safety CI` appears as Required on the next pull request.
4. Then **remove `Credential-free Terraform validation`** from the required checks. Save.
   Keep "Require a pull request before merging" and every other setting.

Until step 4, a pull request that changes no high-risk path never gets the old required
check, so it stays blocked (fail closed); the Owner can dispatch Full CI for it instead.

Rollback: re-add `Credential-free Terraform validation` as required (and remove `PR
Safety CI` if wanted), then revert this change in a new pull request, which restores
Full CI on every pull request and push. Reverting touches `.github/**`, so Full CI runs
on it.

## Dependency updates

`cicd/dependency-versions.json` is the one place that decides pinned versions.
A row names the official source, the allowed line, the values that follow the
version, the files that change as a whole and every place that repeats it.
`excluded` names what is not updated here and why, and `history` names recorded
evidence that keeps the versions it was made with.

Three files form one way, and `dependency_route.py` is its only entrance:

| File | Does | Network | Writes |
| --- | --- | --- | --- |
| `dependency_updates.py` | Table, comparison, release lists, decision, synchronization. Its only command is `check` | No | No |
| `dependency_proposal.py` | Builds at most one complete set of files, or gives the reason why there is none | No | No |
| `dependency_route.py` | `watch`, `propose` and `follow` | Reads the publishers and GitHub | Its work folder, one new branch and one draft pull request |

### The switch

`activation` in the table is `{"state": "stopped", ...}` with every other field
`null`. Then each command ends before its first request, no matter whether a
person or a schedule starts it. `monitor` permits `watch`. `proposals` permits all
three commands. Switching on needs a reviewed pull request of its own that carries
the Owner's decision:

| Field | Meaning |
| --- | --- |
| `decision` | Name of the decision |
| `executor` | The one permitted executor. The approved form is Codex Web with the Owner's GitHub connection |
| `interval_hours` | How often the scheduler of the executor starts `watch`, 24 to 744 |
| `until` | End of the permission |
| `only` | The dependencies, or `"all"` |

The executor needs read access to public repositories, `registry.terraform.io`,
`pypi.org`, `repo.maven.apache.org` and `www.cisa.gov`, and for this repository
write access to contents and pull requests. An update of an Action also changes
workflow files. It gets no other right. A GitHub Actions workflow is not used: it
would need write permission, and no workflow of this repository pushes or opens a
pull request. Standard runners of a public repository cost nothing; the work of the
executor counts against its existing plan. This repository contains no schedule.

### One round

1. `watch` starts with a new folder outside the checkout. It reads the earlier
   update pull requests, the release list and the published advisories of every
   permitted dependency and the KEV catalog, and keeps each raw answer with address,
   time and SHA-256. A source that cannot be read completely holds its dependency.
   Tags of images and Git tags carry no release time, so a person updates those rows.
   `watch.json` gives a reason for every dependency and lists open questions: the
   newest version that is stable, at least 14 days old, inside its line and not
   refused or failed before.
2. The executor answers each question in `assessments/<name>.json`: `authentic`,
   `secure`, `sound` and `compatible` with a reason and official links, one answer
   for every serious or exploited advisory, and every new value, digest and
   generated file (`generated/`). It follows the procedure that the row names.
   `latest` and guessed values are not accepted. An existing generated file that
   stays beside the new one has the value `keep`. Without an answer the fact stays
   `null`, and `null` never passes.
3. `propose` reads the earlier pull requests again, decides, and changes every place,
   lock, digest, file hash and the reviewed CI set together. When a reviewed file
   changes, the first run stops with `security_decision_missing` and the digest of the
   exact set. The independent evaluation and the Owner's decision name that digest in
   `security.json` (`decision`, `checked_at`, `valid_until`, `scope_sha256`). A sentence
   that still names the old version stops until a person lists its file in
   `sentences.json`.
4. Use one private work directory per round. A v2 round binds the executor, the
   activation record, the base and the observation time. Never upgrade an old round
   in place. Reconcile any earlier write before authorizing a fresh watch.
   `propose` rejects out-of-scope records. It checks the saved selection, the
   executor, local and remote main, the decision and UTC expiry before committing,
   immediately before pushing and again before opening the draft. If this fails,
   stop. Preserve a pushed branch for independent inspection. Do not delete it or
   resend either request. When a reply is lost, query the branch or pull request.
   `FILED` requires matching branch, commit, tree, base and files plus one exact
   `Dependency-Update: ` line for the dependency, version and decision digest.
5. `follow` checks the same line and the saved proposal, filing and round records
   before reading the two required runs and the tree they tested. Missing evidence
   or a mismatch blocks review. These checks require a trusted directory and clock. `READY_FOR_REVIEW` lets the review begin. Required CI, independent review
   and the Owner's squash merge stay unchanged. Versions stay fixed while a complete
   verification runs.

```bash
python3 scripts/ci/dependency_updates.py check
```

```bash
python3 scripts/ci/dependency_route.py watch --work NEW_FOLDER --executor NAME
```

```bash
python3 scripts/ci/dependency_route.py propose --work FOLDER --executor NAME
```

```bash
python3 scripts/ci/dependency_route.py follow --work FOLDER --executor NAME
```

### What the results mean

| Result | What exists | Next |
| --- | --- | --- |
| `proposal.json` in the folder | A prepared set, no pull request | Nothing is proven by it |
| `STOPPED_AUTHORITY_BEFORE_COMMIT` | No new remote write | Preserve the inputs and check the authority again |
| `STOPPED_AUTHORITY_BEFORE_PUSH` | A local commit and filing record, no push | Keep the record. Do not resume from the commit |
| `STOPPED_AUTHORITY_AFTER_PUSH` | The pushed branch, no create request from this round | Preserve the branch and consult the Owner before a new round |
| `STOPPED_EARLIER_PROPOSALS_UNKNOWN` | Prior history is unresolved | Stop proposals and reconcile the original evidence |
| `STOPPED_NOT_PUSHED`, `STOPPED_BASE_CHANGED` | No push confirmed | Reconcile possible writes and the base before opening a fresh round |
| `STOPPED_BRANCH_WITHOUT_PULL_REQUEST`, `STOPPED_BASE_CHANGED_AFTER_THE_PUSH` | A branch | If a create request was sent, reconcile an empty PR lookup. Every later round stops until the Owner has decided about the branch |
| `STOPPED_BRANCH_EXISTS`, `STOPPED_BRANCH_WITH_ANOTHER_COMMIT` | A conflicting ref | Preserve the evidence and reconcile ownership. Do not retry or move the branch |
| `STOPPED_PULL_REQUEST_DIFFERS`, `STOPPED_SEVERAL_PULL_REQUESTS` | No unique matching draft confirmed | Reconcile all results. Never close an unrelated PR |
| `FILED` | One draft pull request, read back | `follow` |
| `WAIT` | Runs that have not ended | `follow` later |
| `STOPPED_PULL_REQUEST_CHANGED` | The live PR differs from the filing | Stop review and reconcile the evidence |
| `READY_FOR_REVIEW` | The filing and CI evidence agree at readback | Independent review is still required |
| `STOPPED_CI_NOT_PASSED`, `STOPPED_ANOTHER_TREE_WAS_TESTED` | The draft, kept as evidence | No automatic retry. A visible failure or a lack of matching evidence keeps the version on hold after closure |

### Earlier update pull requests

Ignore confirmed external sources, even if their branch has the update prefix. For a deleted fork with
a null source repository, require a foreign owner in the head label with the matching ref or in the
head user login. Require consistent evidence. A matching branch in this repository still needs its own PR.
When the repo, label and user are all absent or the evidence conflicts, stop the whole round. Before
activation verify this stop and the recovery process below. Never guess the identity of a deleted account.

For a local update, `proposal.json` names the local branch stem. After the commit, append `-at-` and its
full 40-character SHA to obtain the remote branch. Preserve this name and the initial SHA in `filing.json`
before pushing. Use the exact remote name for push, draft creation and readback. Keep the original filing.
Compare the PR count with all listed commits (maximum 250). Walk first parents from the live head. Only
the first commit in that chain may carry the one marker matching the PR body. Read CI on every visible
commit. A visible failure takes precedence. A pass requires one commit, the exact branch rebuilt from
the marker and the live SHA, and successful CI on that branch. Require one parent, the exact set of
first attempts and the same successful aggregate as `follow`, with that parent and commit tree. A
missing or expired historical job log, an extra run or a different tree leaves the version on hold.
Unanchored legacy refs and changed heads
leave CI unknown even with green checks. A rebase copying the marker to a single new commit cannot match
the original name. If the old failure is no longer visible, hold that version as unknown. Never infer a pass.
Extra commits and merges also prevent automatic reuse. `follow` requires the exact original filing.

Do not use Update branch, rebase, force push or branch renaming on these drafts. The name and marker
cannot prove an uninterrupted history if both are replaced or the ref leaves the monitored prefix.
If tampering or a rename is suspected, stop all rounds, preserve the filing and reconcile independently
before any restart. If only main advanced, obtain authorization to close the unchanged PR and start a
fresh `watch` without updating its branch. The same version may qualify after successful original CI,
no other failed or unknown attempt and a fresh decision. A version adopted on a changed head stays
on hold for automated `recovery` as well. A separately reviewed and authorized revert PR remains possible.

Monitoring continues for a traceable change. An open update blocks new proposals. Preserve the filing,
all commit IDs and run evidence. The PM and independent reviewer reconcile the record. After the Owner
decides how to close the changed PR and closure is confirmed, the authorized executor starts a fresh
`watch` in a new directory. Only other eligible versions can proceed.

Unresolved ownership, conflicting markers, an incomplete chain, a count over the limit or an unavailable
response needed to identify the PR, commits or runs stops history processing for all versions. Restore access and evidence, have the PM and independent
reviewer confirm the record and obtain the Owner's restart decision before a fresh `watch`. Keep the stop
if the history cannot be established. Do not edit a marker, replace history or retry a write to clear it.

A lost answer of GitHub never leads to a second push or a second pull request. A
round files once: its folder is not used again after `filing.json` exists. A partial
update never becomes a pull request, and it could not pass:
`test_dependency_updates.py` compares all places with the table in every
`integration_contracts` run.

`renovate.json` stays switched off as well. If it is ever installed, it reads only
the table and lists new releases on its dashboard. It opens no pull request
without an approval there, because it can change only the version row.

### The way back

A recovery is not an update in the other direction. `recovery.json` names the
dependency with the Owner's decision and its reason. The decision then accepts only
the version that the table recorded as `previous`, needs a problem of the used
version and the same evidence of safety for the former one. The old values and
digests come from the table. Afterwards the version that was left stands under
`refused` and is not proposed again. A revert of the squash commit through a
reviewed pull request stays possible.

The offline tests use a GitHub and publishers in memory. They show the rules of the
code. They are no proof that an executor may use these addresses, that a schedule
runs or that a real pull request was opened.
## Residual risks

- Dependencies that code builds without any literal path fragment are not detected;
  configuration directories, explicit rules, over-approximation and Full CI at
  milestones mitigate this.
- A pull request may change its own PR Safety workflow; independent review and the
  automatic Full CI run on `.github/**` changes are the controls, as before.
- Whether a high-risk pull request got Full CI PASS is checked by the reviewer and the
  Owner; PR Safety CI cannot see another workflow's result. Its verdict line names the
  requirement and whether an Owner dispatch is needed.
- Keyword-based detection of changed lines over-approximates (some harmless edits need a
  dispatch) and cannot see a security effect expressed without any listed keyword.
- The pull request binding uses the unauthenticated public API; when it is rate-limited
  the binding is NOT_VERIFIED_BY_WORKFLOW and depends on the manual GitHub check.
- `infra/README.md` still describes the old Full CI triggers.

## Registered Integration Full route

Only an exact one-shot manifest on the approved successor base may register FULL_REQUIRED. The existing high-risk rules are unchanged; unregistered high-risk integration changes fail closed. The read-only Integration Full caller invokes the existing Full validation body from the same commit. PR Safety FULL is not independent Full CI. Trusted premerge reads the exact latest attempt, jobs, checks and reusable-workflow identity from GitHub; a skipped, failed, ambiguous or stale Full receipt is refused. Existing main automatic and Owner-only dispatch routes are retained. The old step3 ref is retained, not rewritten. No real operation is released by CI qualification.


### REG v2 and successor route (candidate)
Explicit v3/v4 routes only. A trusted-base exact revision and one-shot manifest with blob pins must precede any FU execution. No live FU registrations are included. The subsequent OD-HO-06 authorization transport is not yet established; no self-registration or implicit activation. Versioned replacements require all three distinct identities. Never execute proposed modules in the trusted publisher. Closure and Security Record must be independently qualified before release.

REG R1 reserves four reviewed offline FU identities and one v4 INT-00 projection manifest. Reservations are not releases. `evidence` is not a trusted branch ref: the later OD-HO-06 record must be digest-pinned by a separately reviewed, one-path data-only PR into protected `main` (`docs/evidence/REG_V4_OD_HO_06_Anchor.json`). The trusted publisher verifies the main protection and native PR association, exact anchor squash scope, immutable evidence commit/blob bytes, plan, actual initial v4 squash parent/tree, exact projection, scope, expiry, and descendant base with only complete previously registered FU triples. Missing, malformed, revoked or stale authority is a refusal; re-read immediately before success. Operator must also re-read at final Merge Decision (a published status is not revocation-proof). The unprivileged Full runner reads the same exact fetched Git objects before execution, failing closed on missing objects. Its isolated Python child uses `-I -S -B`, empty environment, fixed source path/digest, timeout and exact test inventory. This is process separation, not filesystem or network sandboxing. Trusted premerge never runs FU code. No new action, secret or network domain. v4 is intentionally fixed; later FIX/successor contracts require separate review and must not reuse this initial authorization. The data-only anchor PR and this transport are proposals until independently reviewed and authorized; no activation has occurred.

REG-R2: registered FU revisions are fail-closed without the exact `fu_activation` configuration (trusted premerge and integration_contracts). A change to the OD-HO-06 release anchor `docs/evidence/REG_V4_OD_HO_06_Anchor.json` must be the only changed path; `integration_contracts` validates its schema and the exact immutable evidence commit, path, SHA-256, record time window, REG main and v4 projection before merge.

### Evidence before enabling proposals

A declared executor name and a commit address cannot prove the identities of the Git push and the GitHub API client.
Keep the switch stopped until the runtime operator has bound both authenticated principals to the approved executor,
recorded the source and time of the checks without credentials and arranged a fresh check before each write.
If either binding changes or cannot be confirmed, stop. Never infer it from the command line.

Where renewal is necessary, re-create the exact reviewed contract before each write. The evaluation must already
have started and must remain valid through the write. Preserve a pushed branch if filing stops. Compare the historical PR marker
with the first commit in its visible chain. Reconstruct the bound remote name before crediting CI.
Follow the history rules above for replacements, missing proof and restart.
