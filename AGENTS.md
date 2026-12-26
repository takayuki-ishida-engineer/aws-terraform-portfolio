# Repository guidance

## Authority and source selection

Use the latest Owner-designated, approved MASTER_POLICY, the exact task Decision within it, applicable repository,
design, security, license and ownership contracts, then fixed Git/CI evidence. Use the approved handoff for status.
A policy release, branch name, history, memory, prior AI output or expired delegation grants no authority.
Keep dated references historical. Update documents for substantive changes. Never promote a draft, HOLD or BLOCKED item.
If authority, scope, ownership, inputs, protection, privacy, security, cost or evidence is unclear or conflicting,
stop affected work, record the gap and release condition, and ask the Owner. Continue only independent authorized work.

### Phase gate

- Investigation and design allow static reading of Source, diffs, trees, specifications and existing evidence.
  Implementation allows only approved edits. Reading identities and write results must generate no new validation.
- Outside a verification phase, never run tests, syntax checks, imports for validation, lint, scans, Terraform
  fmt (even check), init, validate, test, plan, provider schema commands, Helm template, Kustomize build,
  `git diff --check`, local CI or dispatch. Never trigger checks indirectly through push, PR, merge or other actions.
- Inspect workflow triggers first. Execution requires an explicit Owner verification-phase decision fixing scope,
  HEAD, Tree, executor, commands, triggered runs, exit and stop conditions. Edit approval cannot waive this gate.
  Apply it to every instruction below, including post-merge checks. Record forbidden checks as NOT EXECUTED and
  hold dependent steps.
- Phase 03 stays static outside an Owner verification window. The execution decision above opens one only after the
  authorized edit and commit: record the actual HEAD, Tree and complete diff, compare them with the reviewed candidate,
  and stop until the Owner explicitly authorizes verification for that fixed candidate. A predicted commit ID is for
  comparison only. The window covers one named unit, its offline checks and its required PR and post-merge CI. Record
  branch, edit, commit, push and PR permissions separately, in the same ticket where permitted. Merge requires a separate
  decision on the reviewed HEAD. The window ends on completion, drift or expiry, covers no later change, and never
  replaces the full independent review or the Local Full CI of Phase 04.
- Phase 04 needs separate entry approval and all handoff prerequisites, including GOV-SEC recertification, GOV-AGENTS
  reconciliation and applicable registration, runner, P1, closure and INT-00.

## Owner decisions, roles and Writer

- Owner controls scope, completion, risk, cost, execution, protected changes, Writer, Guard routes, account,
  rulesets, branch protection, Full CI dispatch, final merge, publication and HOLD release.
- ChatGPT leads. Delegate to Codex or Claude for capability gaps, independence or material uncertainty.
  Broad investigation is read-only. Implementation and execution need specific approval. Avoid duplicate work.
  Separate Writer, CI, independent read-only non-author review and Owner approval.
- Record Decision ID, authority, task, version, branch, Base/HEAD/Tree, exact files, Writer, reservations,
  allowed and forbidden operations, evidence, expiry, dependencies, stop conditions and result.
  One Writer per State, resource and managed attribute. Serialize writes to each file, branch and ledger.
  Resolve candidate, missing or conflicting ownership before writing. Check active reservations independently.
  Design approval grants neither protected edits (O-02) nor ownership changes (O-13/O-21).
- Before protected edits, resolve applicable Guard findings including R-PC4-02. Check hook registration, scope,
  session permissions and audit history separately for Edit and git apply. No reproduction writes or retroactive approvals.
  Stop on denial, unexpected prompt, write, network access, base drift or unmet checks. Never bypass via another route.

## Stop conditions and absolute prohibitions

- Zero additional cost. No paid fallback, larger or self-hosted runners, real AWS/EKS/SaaS tenant operations,
  SSO, STS, OIDC AssumeRole, authenticated AWS APIs, credentials, private keys, real Terraform lifecycle,
  import or State access, deployment, registry push or live fallback. This binds operators and agents.
- No direct main commits, force pushes (including force-with-lease), forced or automatic merges, branch deletion,
  protection bypass, unauthorized ruleset changes or PRs/merges between main and evidence.
- No fabricated evidence, exceptions or approvals. Never weaken checks, tests, assertions, counts or guards to pass.
- Where runtime authorization applies, enforce single use, TTL 1–900 seconds and recheck immediately before effects.
  Reconcile ambiguous results and require fresh authorization after timeout. No runtime authority follows from this rule.
- Require official distribution, version/hash/lock, license/NOTICE and advisory/KEV evidence. Preserve the 14-day
  production release-age gate. Applicable Critical/High findings or KEV block adoption. Never execute untrusted binaries.
- Preserve account/region guards, least privilege, MFA, workload separation, KMS/PKI, private APIs/nodes, symmetric
  routing, firewalls, Istio STRICT mTLS/AuthZ, RBAC/IRSA, NetworkPolicy, admission, digest pins, single-writer
  backup/restore and rotation, idempotency and retry/timeout/recovery boundaries.

## Permanent repository-wide rules

### Terraform architecture and responsibility boundaries

- Separate `dev`, `stg` and `prod`. Roots live at `infra/services/<env>/<region>/<service>/` and own provider and
  backend configuration, infrastructure selection and environment overrides, passing providers to children.
- Reusable child modules in `infra/modules/` own resources, secure defaults, input validation and documented outputs;
  they never configure providers. Add `infra/stacks/` only for concrete reuse value. Keep boundaries, environment
  differences and operational responsibilities clear.

### Resource naming and tags

- AWS: `<project>-<env>-<type>[-<purpose>]`, or `<project>-<env>-<az>-<type>[-<purpose>]` per AZ, lowercase with
  hyphens; `type` is the documented token; with several resources of a type, each gets an abbreviated `purpose`.
- Documented exceptions only: AWS-mandated prefixes, path form for log groups and secrets, underscores where hyphens are
  invalid, `name_prefix` suffixes only for low-risk create-before-destroy; no uniqueness suffix on globally unique names.
  See [naming](docs/deployment-configuration.md#4-resource-naming). Non-AWS objects: `<project>-<purpose>`, keeping
  upstream-mandated names.
- Tag every taggable resource with `project`, `env`, `service` (type token), `managed` (`terraform`) and `Name`. Roots set
  `project`, `env`, `managed` via provider `default_tags`; modules set `service`, `Name`. See
  [tags](docs/deployment-configuration.md#5-tags).

### Effective configuration and feature flags

- Module and Root READMEs document effective values and sources as **Root Override**, **Module Default** or **Module
  Fixed**: modules cover defaults, fixed values, validation and outputs; Roots cover the selection, overrides and
  inherited values. Never document secret values.
- Feature flags only for genuine optional functionality, never to hide breaking changes or replace required settings.
- A change affecting existing infrastructure needs Offline (mock) plan review of address changes, `moved` blocks and
  replace/destroy risk, run in an authorized verification phase. A real AWS plan is never an acceptance condition and is
  not obtained. Emulator plans prove neither real migration safety nor real AWS access.

### Terraform state and scope

- Separate State by environment, region and service, matching the Root boundary. Local State for `dev` by default,
  remote for `stg` and `prod`. A DEV S3 backend is optional and local only, through untracked `backend_override.tf` and
  `*.tfbackend` and a dedicated DEV bootstrap Root's bucket; tracked backends stay `local`. STG/PROD backends need a
  later approved phase. See [State](docs/deployment-configuration.md#3-terraform-state).
- Preserve State, addresses and `moved`; no unapproved import or deletion. Cross-region replication and DR orchestration
  are out of scope.

### Secrets and cloud boundaries
<a id="secrets-and-codex-cloud-boundaries"></a>

- **Secrets Manager approach A only**: Terraform manages metadata; values stay outside it. Never read, pass, create,
  update or output secret values through Terraform, configuration, variables, outputs, plans or State. No ephemeral or
  write-only secret-value alternatives.
- No agent environment (Codex Cloud, Claude Code on the web, CI) requests, adds or uses real AWS credentials, SSO,
  authenticated AWS APIs or real AWS infrastructure.
- Never commit State, plans, local secrets, private keys, credentials or environment files. Keep `.terraform.lock.hcl`
  trackable; leave an untracked lock file as it is until its formal adoption decision.
- Track only non-secret values: per-Root `terraform.tfvars` with documented placeholders, `features.auto.tfvars` and
  `*.example`. Real values (AWS account ID, operator IP/CIDR, notification email, domain names, pre-existing IAM role
  ARNs) live only in untracked `local.auto.tfvars`; no credentials or secrets in any tfvars. Terraform creates secret
  metadata only. Future operators register values manually outside Terraform before use. See
  [values](docs/deployment-configuration.md#1-where-values-live).
- Use non-secret dummies (`000000000000`, `example.invalid`, documentation IPs) or explicit `null`, marked DUMMY /
  EXTERNAL INPUT with the replacement location. Never invent hashes or digests.
- The local workflow and runbook are Source/Offline designs for a future operator workstation (never an agent
  environment or CI/CD), not execution approval. GitHub Actions runs offline checks only. The policy's approved design
  and security contracts (cross-cloud, vendor, security boundaries) bind all implementation.

### Mandatory official AWS Emulator safety controls

Never use production data or application secrets. Require all 14 controls before any Emulator lifecycle:

1. Official version-pinned, signature-verified AWS Emulator; verify publisher identity.
2. Loopback-only local HTTPS endpoint.
3. Emulator-generated credentials and CA only, isolated from real profiles/credentials; keep emulator request
   authentication enabled.
4. Valid TLS certificate verification; never disable it.
5. Telemetry disabled.
6. An isolated network namespace without external routes.
7. Independent proof that real AWS endpoints cannot be contacted; endpoint variables alone are not an isolation boundary.
8. Verified local STS identity with synthetic account `000000000000`.
9. Explicit provider endpoint and synthetic account guard.
10. A disposable standalone Terraform Root and temporary local State, outside the repository and separate from every
    operational Root and State.
11. Plan inspection before Apply or Destroy; reject unexpected managed resources.
12. Exact resource identity verification; never delete pre-existing resources.
13. Independent API checks after creation and deletion.
14. Confirmed resource cleanup, followed by removal of temporary State, credentials, CA and plans. Never count emulator
    shutdown alone as successful Terraform Destroy.

Use a disposable adapter when needed; never modify a production Root or its State for emulator access, and never relax
IAM, networking, authentication, TLS or other security for compatibility. If any control fails, stop before changing
resources. After a failed Apply, clean up only positively identified test-owned resources through the verified endpoint
and report residual state. Never commit or upload raw State, credentials, private keys or saved plans. The phase gate
also applies.

### Emulator verification workflow and evidence

Keep Terraform Native, mock, Python, security, negative and mutation tests. Require affected offline/security
checks before Terraform merges. Emulator runs need separate authority. After implementation and offline checks,
distinguish claimed support from measured behavior, verify all 14 controls independently, exercise applicable
Plan/Apply/Read/Update/Destroy, verify identity and cleanup, record SHA, evidence, unsupported and untested
operations, limits and risks. Only successful operations are EMULATOR DEMONSTRATED.

Dedicated workflows require their own approved PR and post-merge scope. Manual runs use `workflow_dispatch`.
Verify public GitHub Free, standard hosted ubuntu-24.04, capacity and $0 Budgets (Actions, Codespaces, Packages,
Git LFS, AI Credits) before each run. Unknowns block. Owner reports cannot prove Billing. No artifacts, persistent
cache, registry push, LFS or Packages. Preserve checks and protection. Docker isolation needs proof. No docs replay.

**Rehearsal: the Owner's dispatch only.** The limited standing authorization (Owner decision 2026-11-20, PR #74) is
closed and grants nothing. `.github/workflows/aws-emulator-rehearsal.yml` has no push trigger: only the Owner starts it,
on `main`, after approving that run with its scenario, reason and exact SHA. Assess every PR against three needs and
record the answer with its reason, also when no run is needed: the related functionality is complete; the change
materially affects function, safety, verification assurance or the trust in results; a scheduled full verification is
due. A changed path alone requires no run. Combine runs under the same conditions. The evidence registration route must
be ready before a run. `all` is the selected set, not every DEV root or resource. A new trigger, root or scenario needs
its own PR with workflow contract and offline tests, independent review and Owner merge approval. Local or cloud runs,
`aws-emulator-verification.yml` with per-run attestation, unapproved scenarios and extra API trials also need separate
Owner approval. Real AWS is never covered. Billing basis: the Owner's standing configuration (public repository, GitHub
Free, standard runners, $0 Budgets with usage blocking), Owner-reported, not a run-time audit; if a premise fails or is
uncertain, the Owner starts no run. At run time the workflow
fails closed before any resource operation unless `main` is at the exact SHA with the Owner as actor and triggering
actor, the repository is public, it is attempt 1, a standard `ubuntu-24.04` runner has capacity and a local Docker
daemon, packages and CA are verified, the namespace is isolated and real-AWS unreachability is proven. PASS needs
measured resource IDs, independent API checks and cleanup. The workflow stays non-required and read-only (`contents:
read`), with no secrets, artifacts, persistent caches, registry pushes, or larger or self-hosted runners. Full CI and
required checks never gain an Emulator lifecycle.

**Evidence ledger.** Append every formal run, including failures and stops, to
`docs/evidence/emulator-runs/<run_id>-attempt-<n>.json` and [index](docs/evidence/emulator-runs/index.md).
- Record workflow, run/attempt, HEAD, event/times, script/input hashes, versions, included/excluded roots and
  addresses, all 14 controls, operations, independent IDs, deletion/cleanup receipts, failure step/cause,
  risk, log/summary URLs and gap provenance. Never infer missing values. Missing summary-record permits only
  BLOCKED, FAIL or INSUFFICIENT_EVIDENCE from metadata, steps and logs.
- [Harvester](scripts/emulator-evidence/README.md) accepts trusted metadata and allowlisted records only.
  Reject unknown fields, oversize, newline/control characters, sensitive or personal data, State, plan, tokens,
  private keys and root/account mismatches. Keep negative, mutation, tamper and harvest checks in Offline Contracts.
  No raw logs. Neither tests nor harvesting trigger rehearsal.
- For ledger registration only, the preflight classification of a hypothetical manual Edit must return
  `deny` for both `docs/evidence/emulator-runs/actions-runs.json` and `docs/evidence/emulator-runs/index.md`,
  and `ask` for each new entry in the approved set. Only those two expected denials are accepted despite
  the general stop-on-denial rule. They grant no write access. Any other denial, any unexpected result,
  or any refusal of an actual action (including generation) stops the operation. Never hand-edit or
  substitute another method. Use only the authorized generation procedure below.
- For any unexpected attempt or run, stop and preserve the evidence privately. A new Owner decision must identify
  the complete outstanding scope before recovery. It does not authorize the event or override separate registration.
- Register a run only by the [harvester procedure](scripts/emulator-evidence/README.md#registering-a-run), as the
  Writer named in the decision: `ledger_run_list.py` writes the entry and actions-runs.json from saved API answers,
  `harvest.py index` writes the index, first in a copy outside the repository. The reviewer fetches the answers again and
  must get the same bytes. Nobody edits the two generated files by hand: the Guard keeps refusing that, and its one
  exception (2026-12-21) is spent. PR Safety accepts only new entries and exactly the generated bytes. Preserve every
  original entry byte for byte. For a later attempt, only the latest snapshot fields allowed by the ledger contract may change. Start no run before this route, its Writer and its permissions are settled, and never repeat a run to
  replace a result.
- Reconcile actions-runs.json as of its snapshot for missing runs/attempts, duplicates and fetch errors.
  Use one separately reviewed PR per run ID. Include every outstanding attempt of that run in order, keeping
  existing entries unchanged. Review each entry and both generated files. Never combine distinct runs under
  this rule. If full reconciliation prevents separate registration, preserve all evidence and stop for a new review.
  Past approvals do not apply. Do not schedule another execution to use this recovery procedure.
  Required CI and Owner merge must finish before the next main change or within seven days of the earliest run,
  whichever comes first. Late or unrecoverable means EVIDENCE_GAP. Append corrections with reasons and history.
  Never edit evidence. Workflows never push or open PRs. Confirm retention with Owner (max 90 days).
  Badges, links and summaries are transient. Local containers give LOCAL PRELIMINARY evidence only.

**Result classes.** PASS (actually demonstrated); PARTIAL (part of required behavior); PARTIAL-SKIP (one emulator API
unimplemented with actual evidence such as HTTP 501; skip only it, record untested behavior); FAIL (Terraform defect:
correct and retest); BLOCKED (installation, connectivity, isolation or runtime prerequisite unmet);
EMULATOR_COMPATIBILITY_BLOCKED (known fidelity gap; never a reason to weaken security); NOT_TESTED; EVIDENCE_GAP /
INSUFFICIENT_EVIDENCE (never success); LOCAL PRELIMINARY. Unsupported APIs and failed setup are never successful tests.
A new external download domain needs user permission; no unapproved mirrors or network-policy bypass. Report residual
risk when compatibility blocks a significant check; real AWS is never a fix or fallback.

### Completion vocabulary and claim limits
<a id="portfolio-completion-and-historical-emulator-evidence"></a>

Use the controlling policy's exact status classes. Keep Source, offline, Emulator, live proof and Production
Qualification distinct. Preserve gaps and residual risks. [Historic demonstration](docs/portfolio-verification-policy.md#representative-emulator-workflow--aws-emulator-demonstrated-for-the-vpc-scenario)
covers only disposable `aws_vpc.proof`, excluding modules and other services. New versions/scenarios need new
evidence. No inference of real deployment, IAM, network, security, cost, availability, recovery or completion.
HOLD old Live terms (G01–G07, JPY 10,000 DEV, 72-hour teardown). Future scope requires new Owner cost and
execution decisions and independent review.

### Git workflow and verification

For approved changes use a dedicated new branch from latest main unless the Decision specifies another base.
Read-only tasks stay at their designated reference. Keep changes minimal and preserve unrelated content.
Follow `.editorconfig`. Inspect diff, scope and secrets. Run required checks only under the phase gate.
Authorize commit, push and PR separately. Require exact-HEAD CI, independent review, explicit Owner approval,
Owner squash merge and readback. Correct on the open branch. Keep merged branches and never reuse them.
Never start duplicate queued/running workflows, push during PR CI or accept cancelled runs. Wait for post-merge
tree verification and all push runs before the next push or merge. Never cancel active runs.

### CI execution policy (Owner decision 2026-11-23)

Preserve OD-CI-CONS-01, serial Owner squash merges, required checks, triggers and $0 cost. Bind results to
HEAD, Base, tested Tree, Run and Attempt. Keep 60-minute ceilings except 120 minutes for
`terraform-offline-ci.yml / offline-validation` and `pr-safety-ci.yml / shard_terraform`.

**PR Safety CI** runs on every main PR. Preserve generated `pr-safety-ci.yml` from `pr_safety_workflow.py`,
hygiene, secret prevention, Terraform fmt, workflow safety, tooling tests, live guards and changed-file parsing.
Map configurations, module dependencies and inputs via `scripts/ci/impact_map.json`. Execute selected steps
as in Full CI and verify the exact set. Unmapped paths, uncertain dependencies or >300 changed files fail closed.

**Full CI** (Terraform offline CI / Credential-free Terraform validation) preserves checks, mutations and evidence.
Keep `tests/expected-counts.json` via `scripts/ci/expected_counts.py`. Never derive counts from results.
Decreases need approved_reductions and high-risk review.
- PR Safety IMPACT is never Full. Fake-only changes or count increases alone require no Full. High-risk paths
  (including `CLAUDE.md` and `.claude/**`), sensitive Terraform/guard lines or count decreases require Full.
  PR Safety success with aggregate verified FULL mode on attempt 1 satisfies both on that HEAD.
  No separate Full workflow starts on pull_request or main push. Never rerun a squash-merged HEAD.
- Only Owner may dispatch Full on a PR branch containing current main, naming PR, 40-hex HEAD and reason
  (milestone, designated final Claude task, Codex Root completion or designated high risk).
- Require PR Safety CI PASS on exact HEAD and Full CI PASS where required before review approval or merge.
  Milestones need both, Offline Contracts success, independent review and Owner approval.
  Never reuse prior HEAD results or accept skipped, pending, running or cancelled work. Report run ID, attempt and mode.
- Reports name the PR URL, exact HEAD, PR Safety CI result, Full CI result or FULL CI NOT RUN, and Offline Contracts.
- On failure: stop, read the failed step and logs, make the smallest correction on the same branch within the
  re-approved scope, and re-verify required CI on the new exact HEAD. A Full CI failure stops milestone completion and
  merge approval.
- Before merge: PR HEAD equals the reviewed SHA, base `main` is unchanged since review, required CI (and Full CI where
  required) succeeded on that HEAD.
- A dispatch binds PR number, branch, exact HEAD and base via the read-only public API; if unavailable the record says
  NOT_VERIFIED_BY_WORKFLOW and reviewer and Owner match them.
- After an Owner-approved squash merge, run `scripts/ci/merge_check.py` with squash commit, reviewed HEAD, reviewed base
  and recorded `tested_tree`: the only parent is that base and the squash tree equals the reviewed HEAD's tested tree;
  on mismatch, stop.
- `main` is protected with `PR Safety CI` as required check; a past confirmation is not a current guarantee, so read
  protection back before relying on it. Full CI is not a required check but stays mandatory where required here. Only
  the Owner changes Branch Protection; never use admin bypass, force merge or disabled protection.
- Changing the map, the generator or a workflow is a high-risk CI change needing Full CI. The dispatch-only Emulator
  trigger, the fourteen controls, the evidence ledger, Offline Contracts, credential-free CI, SHA-pinned least-privilege
  Actions, non-cancelling runs and $0 cost stay unchanged.

### CI-PERF-01 adopted runtime contract
<a id="ci-perf-01-full-ci-performance-master_policy-1251"></a>

Adopted by OD-PERF-02-A/B ([details](scripts/ci/README.md#adopted-runtime-test-runner-ci-perf-01b-od-perf-02)).
`scripts/ci/runtime_test_runner.py` runs offline Receipt and Apply tests in resource-bounded fork-per-task isolation;
Full CI uses `--workers auto` (at most four, bounded by CPU affinity, cgroup quota and memory); default one worker; an
over-budget request fails with no fallback; Plan and Status stay serial. Each task gets a fresh child, private
HOME/TMPDIR/XDG/Helm dirs, a credential-free environment with `KUBECONFIG=/dev/null`, its own process group under a
subreaper, bounded deadlines and checked cleanup. The parent is single-threaded with no unexpected descriptor or lock,
behind a `close_fds=True` boundary with no allowlisted descriptor; exit codes and signals propagate. Missing,
duplicate, unknown, crashed or timed-out work, invalid lifecycle or result, and baseline or fixture failure fail closed.
All 252 runtime Test IDs, 616 mutation definitions, 276 parallelized mutations, 125 witnesses plus 5 inline baselines
and both suite counts are kept. `"runtime_runner": "candidate"` is an evidence-format identifier, not adoption status.
Accepted residual risks (OD-PERF-02-C) permit no real operation or OPEN decision. Further performance work (more
parallelism, persistent caches, paid or larger runners, Receipt/Journal changes) needs its own Owner approval; nothing
is removed, skipped or weakened for speed.

### Verification scope and execution efficiency
<a id="codex-execution-efficiency-and-verification"></a>

In authorized verification, cover affected components, security, negative and mutation cases. Broaden uncertain
scope. Never trim IAM/trust, exposure/network, Secrets Manager/KMS, provider, State/backend/account, cross-module
dependencies, ownership, destructive lifecycle or Actions coverage. Leave unrelated verified regression to CI.
Never narrow impact selection or skip Full checks. Local success cannot replace CI. Report changed files, actual
checks/results, NOT EXECUTED items and checks left to Actions. Avoid redundant reads, polling, logs, agents,
speculative fixes and repeat successes absent changes, new evidence or required revalidation.

## Open decisions and retained limits
<a id="current-work-and-remaining-order-master_policy-19"></a>
<a id="current-work-and-remaining-order-master-policy-v145-19"></a>

Current work, order and roles come from the controlling policy and the latest Owner-approved handoff record, never from
this file. Listing is not approval; each task starts only on explicit Owner instruction. Retired phase restrictions and
old procedures are not re-executed, and their expiry authorizes nothing. HOLD until reconciled with current Decisions
(retained, never widened):
- Runtime decisions (Source/Offline only): D2, D3, D5–D13, D16–D19 and D23 approved, including G9 registration pinning
  and the Fake-only atomic namespace gate (real cascade safety NOT_VERIFIED); D1, D4, D14, D15 and D20–D22 OPEN. Live
  probes, managers, effective permissions, real transport authentication and real API atomicity are undecided and
  unverified.
- Real Apply and Destroy BLOCKED; NP-2B and NP-3 PAUSED; the recorded V7-B/C/D, DB, Delivery and CloudFront pauses
  stand until the Owner reconciles them with the current roadmap; approved contracts are not widened.
- Fake-only engines are never Live procedures. No agent implements an OPEN decision on its own judgment; stop on any
  real operation, contract widening, unapproved cost or missing required CI.
- Closed arrangements (CI-PERF-01 responsibilities, PR #104 corrective work, PR #101 one-time exception) are not
  precedents.

## References and history

- [Deployment configuration](docs/deployment-configuration.md), [CI](scripts/ci/README.md),
  [verification policy](docs/portfolio-verification-policy.md), [Step 2 record](docs/step2-emulator-rehearsals.md).

[Fixed AGENTS history](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/06a7e3eafe1bbe3db772e9522d9c883bc021a438/AGENTS.md)
records v18 authority and PR #128 (L1–48), Emulator evidence (352–379), CI-PERF-01 (500–593),
former Phase 3 (637–674) and superseded roles and sequences (675–826). No historical grant is renewed.
