# CI change candidates for the Option C pre-implementation branch

**Status: CANDIDATE PATCHES, NOT APPLIED ON ANY BRANCH.** No protected file is edited
on this branch. The patches under [`ci-patches/`](ci-patches/) were produced and
verified only in isolated, detached verification trees outside the repository (never
pushed). Applying any of them is a CI or Core change: high-risk, FULL mode,
independent review, the Owner decisions named below, and Owner merge approval.
Counts come from the committed test files, never from a CI run. No existing count,
check, mutation or protection is reduced, skipped or weakened.

## 1. Patches

| Patch | Files | Purpose | Owner decision needed |
| --- | --- | --- | --- |
| [`0001`](ci-patches/0001-impact-map.patch) | `scripts/ci/impact_map.json` | 23 new configurations in `planned_configurations` (19 modules, 4 roots), a `preimplementation-candidates` rule for `cicd/**` and `docs/preimplementation/**`, and `high_risk.terraform-security-boundary` regenerated with the `impact.py` rules (14 → 29 files) | CI change; closure requalification (section 5) |
| [`0002`](ci-patches/0002-full-ci-preimplementation-step.patch) | `.github/workflows/terraform-offline-ci.yml`, `scripts/ci/impact_map.json`, `scripts/ci/expected_counts.py`, `tests/expected-counts.json` | Full CI step `preimplementation_drafts`: 28 configurations, 138 native test runs, its summary row, step registration and reviewed counts | CI change; new count suite; closure requalification |
| [`0004`](ci-patches/0004-network-firewall-policy-arn.patch) | `infra/modules/network_firewall/main.tf.json`, network-protection `main.tf.json` | Closed Draft firewall takes `firewall_policy_arn` from `network_firewall_policy`; the fixture gate stays exact | Functional unit PR-S (S7) |
| [`0005`](ci-patches/0005-tfstate-backend-keys.patch) | `infra/services/dev/ca-central-1/tfstate/main.tf` and two tests | One DEV State key per S3-capable catalog root (6 → 19) | LR-TFSTATE (Core root `tfstate`) |
| [`0006`](ci-patches/0006-provider-locks-vault-artifactory.patch) | new `vault-config` and `artifactory` `.terraform.lock.hcl` | gpg-verified hashes for hashicorp/vault 5.14.0 and jfrog/artifactory 12.11.14; needed by 0002 | Lock files are closure paths: closure requalification |
| [`0007`](ci-patches/0007-ownership-preimplementation-writers.patch) | `infra/catalog/ownership.json`, `infra/modules/context/tests/test_int00_contracts.py` | CANDIDATE writer rules for branch paths without a writer | INT registration: `contract_target` refuses unregistered catalog changes (`NOT_REGISTERED`), so this needs a registered integration manifest |
| [`0008`](ci-patches/0008-architecture-v2-karpenter.patch) | `docs/architecture-v2.md` | Karpenter application NodePool model instead of Cluster Autoscaler wording | GOV design decision |
| [`0009`](ci-patches/0009-core-vpc-inspection.patch) | Core `vpc` module (`inspection.tf`, `main.tf`, `routing.tf`, `variables.tf`, README), network root (`inspection.tf`, `main.tf`), `check_network_configuration.py`, `network_cases.json`, `check_committed_values.py` | Network Firewall inspection tier with two-phase routing and the extra interface endpoint services; the pinned checkers updated for the new outputs and declarations (reviewed declared-address total 101 → 107) | Core change to C1 `network`; closure requalification (pinned checkers) |
| [`0010`](ci-patches/0010-ci-integration-historical-count-schema.patch) | `scripts/ci/test_ci_integration.py` | T74/T76 analyse the fixed historical trees against the count schema of their own time (`POST_HISTORICAL_SUITES`); current trees keep the full schema | CI change; closure requalification. Needed by 0002 |

Order: 0001, 0002, 0010 and 0006 together (the CI step needs all four), then
`python3 scripts/ci/pr_safety_workflow.py --write` (the PR Safety workflow is
generated, never hand-patched). 0004, 0005, 0007, 0008 and 0009 are independent of
each other and of the CI step. Every patch applies with `git apply --check` to this
branch's HEAD; 0002 applies on top of 0001 (both edit `impact_map.json`).

## 2. Verification performed (local, isolated trees, credential-free)

Tools: Terraform 1.17.0 (sha256 and gpg signature verified), the providers of the
reviewed locks, helm 3.22.1, kustomize 5.7.1, kubeconform 0.7.0. Workflow steps
were run with their own `run:` scripts by a local runner with a credential-free
environment and a synthetic local run identity (`GITHUB_RUN_ID=1`); this is a local
reproduction, not a GitHub Actions run.

| Check | Tree | Result |
| --- | --- | --- |
| `impact.py check` / `select` in a simulated pull_request (merge of the tree into `main` `06a7e3e`) | branch + 0001 + 0002 + 0006 (+ regenerated PR Safety workflow) | PASS; verdict REQUIRED - FULL MODE - HIGH-RISK PATHS; tested tree `6d0f32cb489deb4e3072a65345c1b782b0bd4292` |
| `impact.py check` | branch alone | FAIL closed `configurations_do_not_match_map` (expected without 0001) |
| `pr_safety_workflow.py --check` | branch; branch + patches after `--write` | PASS |
| Full CI steps, local ordered reproduction | branch + 0001 + 0002 + 0010 + 0006 | 38/38 steps exit 0; see section 3 |
| `preimplementation_drafts` mock tests | 28 configurations | 138 runs PASS |
| T74 / T76 | + 0010 | PASS; control without 0010 fails `expected_count_suites_differ_from_steps:preimplementation_drafts` |
| `dev`, `root_integration`, `network`, `platform`, `eks_platform`, `private_ingress`, `vpc`, `api`, `tfstate`, `registry`, `developer_access`, `committed_values` steps, in order | branch + 0009 (clean clone) | all exit 0; `committed_values` needed the reviewed declared-address total raised 101 → 107 (the six new network declarations), now part of 0009 |
| Inspection behaviour (scratch-only test, not in the patch) | 0009 `vpc` module | 4/4: phase 1 keeps NAT routes, phase 2 moves only active AZs, symmetric return route, cross-AZ NAT rejected |

## 3. Local Full CI reproduction (branch + 0001 + 0002 + 0010 + 0006)

One ordered run of the `offline-validation` job of `terraform-offline-ci.yml` on a fresh
throwaway clone in a simulated pull_request context: HEAD is the merge of the
verification tree into `main` `06a7e3e`; tested tree
`9158bfbde8b2246e830c0526351755b6ba02f2ef`; fresh `RUNNER_TEMP`; Terraform 1.17.0 and
the reviewed provider locks; no credentials. This is a local reproduction, not a
GitHub Actions run, and it is no CI PASS.

| Steps | Result |
| --- | --- |
| `provider_cache`, `storage_after_cleanup`, `format`, `hygiene`, `ci_policy`, `dev`, `storage_after_first_init`, `root_integration`, `network`, `platform`, `eks_platform`, `private_ingress`, `vpc`, `secrets`, `account_policies`, `iam`, `cloudwatch_logs`, `reference`, `self_tests`, `lambda_workload`, `artifact_bucket`, `http_api`, `r1_r2_guards`, `kubernetes_runtime`, `kubernetes_runtime_plan`, `kubernetes_certificates`, `image_mirror`, `cognito`, `api`, `rest_core`, `tfstate`, `registry`, `developer_access`, `committed_values`, `storage_after_modules` (exactly the 22 expected configurations), `toolkit`, `integration_contracts` (27 draft suites), `preimplementation_drafts` (28 configurations, 138 runs) | 38/38 exit 0 (2907 s of step time) |
| `trigger` (`full_ci_trigger.py`, `integration_evidence.py closure`) | not run in the ordered run; the closure part is refused for the patches (section 5) |
| `disk_cleanup`, `terraform` (download), `checkout`, `summary`, `storage_final` | not run locally: runner-host cleanup with `sudo`, network download (the same Terraform 1.17.0 was verified locally instead), Actions-only steps |

Earlier partial runs in this pass failed only where a step's prerequisite had not run
in that partial run (`K8S_RUNTIME_HELM` from `kubernetes_runtime`, `iam-tests.jsonl`
from `iam`, roots not initialized for `committed_values`, `storage_after_modules`
measured after `preimplementation_drafts`). In this ordered run each passes.

AWS Emulator Offline Contracts (`aws-emulator-contracts.yml`: verification unit
tests, rehearsal gate tests, ledger tests, `harvest.py check`) on the same tree: 4/4
exit 0. No emulator was started.

## 4. Changes deliberately not proposed

- **`kubernetes/dependencies.lock.json`, `kubernetes/images.lock.json`.** The runtime
  contract records both; adding add-on or GitOps charts would change it and need
  vendored archives. Pins stay in
  [`kubernetes/gitops/pins.preimplementation.json`](../../kubernetes/gitops/pins.preimplementation.json)
  (35 images, 10 https charts, 4 OCI charts; `ci-patches/tools/verify_pins.py check`
  PASS; its 18 offline tests PASS). STG/PROD need their own image lock: the
  `registry` root validates `images.lock.json` against `<project>-<env>-ecr-*` names.
- **`infra/catalog/directories.json`.** The four new DEV roots are outside the 20
  release-scope roots; adding them is an Owner scope decision.
- **FU registration (`tests/verification.d/`, `tests/expected-counts.d/`).** No new FU
  is created here.

## 5. Blocker: integration closure requalification (Owner decision)

`scripts/ci/integration_contract.json` `core.closure` (decision
`OD-V18-DOC-CLOSURE-REQUALIFICATION-01`) pins 78 baseline paths and 79 delta blobs.
`integration_evidence.repository_closure()` refuses any change under `.github/`,
`scripts/ci/`, `scripts/repository-hygiene/`, any lock file or any pinned path
(`unqualified_repository_delta`) unless a new requalification record binds it:
protected base, an `OD-…` decision, the scope digest, `checked_at` and `valid_until`.
`integration_evidence.py closure` was run in isolated clones of this branch's HEAD
with `origin/main` at `06a7e3e`, one patch at a time:

| Tree | Result |
| --- | --- |
| branch alone | `passed_finite_scope`, `current_closure_changes: []`; `SECURITY_REASSESSMENT_DUE` (the expired risk record of the existing closure, unchanged by this branch) |
| + 0001 | refused `closure_source_pin:scripts/ci/impact_map.json` |
| + 0001 + 0002 + 0010 | refused `closure_source_pin:scripts/ci/expected_counts.py` |
| + 0010 | refused `closure_source_pin:scripts/ci/test_ci_integration.py` |
| + 0001 + 0002 + 0010 + 0006 (simulated PR) | refused `unqualified_repository_delta` for the two new lock files |
| + 0009 | refused `closure_source_pin:infra/modules/vpc/tests/check_network_configuration.py` |

So every CI patch needs that requalification before required CI on GitHub can pass
with it. It is not fabricated here. Without the patches, PR Safety CI fails closed at
the impact check (`configurations_do_not_match_map`). Either way the branch is not
merge-ready on its own.
