# CI change candidates for the Option C pre-implementation branch

**Status (pass 6, 2026-12-12): CANDIDATE PATCHES.** Pass 6 ("Complete Implementation
First") integrated the non-protected source of `0004`, `0005` and `0009` into this
branch (see section 6); the protected parts stay patches. No protected file is edited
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
| [`0004`](ci-patches/0004-network-firewall-policy-arn.patch) | `infra/modules/network_firewall/main.tf.json`, network-protection `main.tf.json` | **Integrated in pass 6** (`9b989a8`); file kept as history. Closed Draft firewall takes `firewall_policy_arn` from `network_firewall_policy`; the fixture gate stays exact | Functional unit PR-S (S7) for adoption |
| [`0005`](ci-patches/0005-tfstate-backend-keys.patch) | `infra/services/dev/ca-central-1/tfstate/main.tf` and two tests | **Integrated in pass 6** (`9b989a8`); file kept as history. One DEV State key per S3-capable catalog root (6 → 19) | LR-TFSTATE (Core root `tfstate`) for adoption |
| [`0006`](ci-patches/0006-provider-locks-vault-artifactory.patch) | new `vault-config` and `artifactory` `.terraform.lock.hcl` | gpg-verified hashes for hashicorp/vault 5.14.0 and jfrog/artifactory 12.11.14; needed by 0002 | Lock files are closure paths: closure requalification |
| [`0007`](ci-patches/0007-ownership-preimplementation-writers.patch) | `infra/catalog/ownership.json`, `infra/modules/context/tests/test_int00_contracts.py` | CANDIDATE writer rules for branch paths without a writer; regenerated in pass 6 (431 → 467 rules, new digest) for `apps/sample-api`, `delivery_pipeline`, `instance_schedule_controller`, `vpc_database_tier`, `dynamodb_gateway_endpoint`, `eks_cluster_addons`, `eks_zonal_node_groups`, and in pass 7 (→ 469) for `event_integration_adapter` (PR-O) and `kubernetes/tests/check_environment_lock.py` (RT-01), and in pass 8 (→ 470) for `infra/modules/backup_protection` (PR-O), and in pass 9 (→ 479) for `s3_purpose_buckets`, the `storage` root, `route53_dns`, `platform_addon_identities`, `kubernetes/addons/istio-cni` (PR-C), `ssm_automation_runbooks` (PR-O), `kubernetes/platform-bootstrap/security`, `kubernetes/addons/approver-policy` (PR-S) and `kubernetes/apps/data-workloads` (PR-A), and in pass 10 (→ 490) for `api_gateway_rest_private` (PR-C), `redshift_serverless_warehouse` (PR-A), `kubernetes/tools/addon_values.py` and the eight add-on image manifests (RT-01) | INT registration: `contract_target` refuses unregistered catalog changes (`NOT_REGISTERED`), so this needs a registered integration manifest |
| [`0008`](ci-patches/0008-architecture-v2-karpenter.patch) | `docs/architecture-v2.md` | Karpenter application NodePool model instead of Cluster Autoscaler wording | GOV design decision |
| [`0009`](ci-patches/0009-core-vpc-inspection.patch) | Now only `scripts/local-workflow/check_committed_values.py` (protected) | The source part (Core `vpc` inspection tier, network root, `check_network_configuration.py`, `network_cases.json`) is **integrated in pass 6** (`9b989a8`). The remaining protected change adds the network firewall declarations to `LEGACY_DECLARATIONS` (reviewed declared-address total 101 → 107) | Core change to C1 `network`; closure requalification (pinned checkers) |
| [`0010`](ci-patches/0010-ci-integration-historical-count-schema.patch) | `scripts/ci/test_ci_integration.py` | T74/T76 analyse the fixed historical trees against the count schema of their own time (`POST_HISTORICAL_SUITES`); current trees keep the full schema | CI change; closure requalification. Needed by 0002 |
| [`0011`](ci-patches/0011-stg-prod-mirror-and-runtime-lock.patch) | `scripts/local-workflow/mirror_images.py`, `scripts/local-workflow/k8s_runtime.py` | Pass 7: `--environment`, `--image-lock` and `--services` for the mirror (STG/PROD read the materialized environment lock; a DEV lock or the DEV roots are refused for STG/PROD), and the runtime evidence check binds `image_lock_sha256` to the lock actually used and `environment` to the input scope | Protected path (`scripts/local-workflow/**` change authority); its mutation tests (`test_mirror_images.py`, `test_k8s_runtime.py`) need cases for the new arguments and evidence field. Independent of the CI patches |
| [`0012`](ci-patches/0012-developer-access-hardened-image.patch) | developer-access root and Core `developer_access` module | Pass 7: hardened image input and the Terraform-owned agent log group (section 7) | Core change with its pinned checkers |
| [`0013`](ci-patches/0013-artifact-bucket-noncurrent-retention.patch) | Core `s3_artifact_bucket` | Pass 8: optional noncurrent version expiry and multipart cleanup (section 8) | Core change; closure requalification |
| [`0014`](ci-patches/0014-addon-image-lock.patch) | `kubernetes/images.lock.json` | Pass 10: eight add-on image entries (install-cni, four cert-manager images, approver-policy, privateca-issuer, policy-controller) pinned to the index digests of the raw manifests under `kubernetes/image-manifests/` (section 10) | Protected lock (RT-01, closure path); companion CI changes in section 10 |
| [`0015`](ci-patches/0015-c3-workload-contract.patch) | `kubernetes/platform-bootstrap/inventory.json`, `kubernetes/gitops/projects/m2a-workloads.json` | Pass 10: twelve namespaced workload kinds and `allowed_workload_namespaces` (`${project}-app`, `${project}-data`); status stays `BLOCKED` (section 10) | Writer PR-C; contract status by Owner decision only |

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

## 6. Pass 6 integration and new protected-change candidates

Pass 6 puts implementation first; verification, CI realignment and closure
requalification are deferred to a later instruction. Nothing below was run.

| Item | State | Target paths | Owner decision / authority needed |
| --- | --- | --- | --- |
| 0004, 0005, 0009 source | Integrated on the branch | firewall Closed Draft, tfstate root, Core `vpc` and network root | Functional unit / Core root adoption (S7, LR-TFSTATE, C1 network); closure requalification for the pinned checker `check_network_configuration.py` |
| 0009 remainder | Patch | `scripts/local-workflow/check_committed_values.py` | Protected path; `scripts/local-workflow/**` change authority |
| 0007 regenerated | Patch | `infra/catalog/ownership.json`, `test_int00_contracts.py` | INT registration (17 tracked paths outside this branch scope, such as `.claude/**`, `CLAUDE.md` and evidence files, still have no writer; not addressed here) |
| Impact map and Full CI step | Patches 0001/0002 do **not** yet list pass-6 paths (`apps/**`, `infra/modules/delivery_pipeline`, `infra/modules/instance_schedule_controller`, `ops/lambdas/instance_schedule`); PR Safety CI fails closed on unmapped paths until they are added | `scripts/ci/impact_map.json`, `.github/workflows/terraform-offline-ci.yml`, `tests/expected-counts.json` | CI change (high-risk, Full CI) and closure requalification; regenerate 0001/0002 in the CI stage |
| STG/PROD image mirroring and rendering | Not changed | `scripts/local-workflow/mirror_images.py`, `k8s_runtime_apply.py` (protected), `kubernetes/tools/common.py`, `kubernetes/tools/validate.py` | They name `<project>-dev-ecr-<purpose>`; the materializer now generates an environment lock for the registry root only. An environment parameter needs an authorized runtime change with its mutation tests |
| Application source path | New top-level `apps/` | `apps/sample-api/**` | Repository hygiene and secret scanners may need rules for Java/Maven files; scanner configuration is protected (`scripts/repository-hygiene/**`) |
| Supply-chain workflow adoption | Candidate under `cicd/` | `.github/workflows/**` | CI change; GitHub environments `image-publish`, `image-deploy` (Owner settings) |
| Existing tests touched | Additive only: `technology_selection.tftest.hcl` +2 runs; `test_materialize.py` +2 tests; new module tests for delivery and schedule control; `preimpl_database_wiring.tftest.hcl` rewritten for the moved network ownership (2 runs) | — | Expected counts for these suites are recorded in the CI stage, never from observed runs |

## 7. Pass 7 additions (not run)

| Item | State | Target paths | Owner decision / authority needed |
| --- | --- | --- | --- |
| STG/PROD rendering | Implemented on the branch | `kubernetes/tools/common.py`, `render.py`, `validate.py` (`--image-lock`; the fixture stays DEV; a lock naming another environment is refused); tests `kubernetes/tests/check_environment_lock.py` | Runtime contract change for B2 (independent review); the existing check_runtime mutation set is unchanged |
| Hardened developer access image | Patch [`0012`](ci-patches/0012-developer-access-hardened-image.patch) (Terraform only) | developer-access root (`hardened_ami_id`, null keeps the public parameter) and Core `developer_access` module (Terraform-owned host log group, write-only agent policy limited to the `CWAgent` namespace) | Core change to C-root developer-access; its checkers `check_root.py` (pinned `ami_id` line) and `check_developer_access.py` (single managed policy, fixed resource set) change in the same authorized change; FU A5 for the image |
| STG/PROD mirror and runtime evidence | Patch 0011 | the mirror and runtime evidence scripts under the protected local workflow | Protected path |
| Impact map and Full CI step | Patches 0001/0002 still do not list the pass-6 and pass-7 paths: `apps/**`, `cicd/promotion/**`, `infra/modules/delivery_pipeline`, `infra/modules/instance_schedule_controller`, `infra/modules/event_integration_adapter`, `ops/lambdas/instance_schedule`, `ops/lambdas/event_forwarder`, `kubernetes/tests/check_environment_lock.py`, `kubernetes/gitops/alternatives/apm/appdynamics*`, `packer/**` and `ansible/**` additions | impact map, offline CI workflow, expected counts | CI stage (deferred by the pass-7 instruction) |
| Ownership | 0007 regenerated in pass 7 for the new paths | `infra/catalog/ownership.json` | INT registration |
| Existing tests touched | Additive: `technology_selection.tftest.hcl` (+1 run, 2 assertions changed for the new status and the BMC binding), `delivery_pipeline_mock.tftest.hcl` (+5 runs); new suites `event_integration_adapter_mock.tftest.hcl`, `test_forwarder.py`, `test_promote.py`, `check_environment_lock.py` | — | Counts recorded in the CI stage |

## 8. Pass 8 additions (not run)

| Item | State | Target paths | Owner decision / authority needed |
| --- | --- | --- | --- |
| Backup protection | Implemented on the branch (M2a null) | `infra/modules/backup_protection`, backup root `preimpl-backup-protection.tf`, `eks_cluster_addons` `snapshot_controller`, `kubernetes/platform-storage/*`, `kubernetes/gitops/alternatives/eck/snapshot.template.yaml` | Functional unit (PR-O backup, PR-C platform-addons) for adoption; Vault Lock mode is an Owner decision |
| Artifact bucket noncurrent expiry | Patch [`0013`](ci-patches/0013-artifact-bucket-noncurrent-retention.patch) | Core `infra/modules/s3_artifact_bucket` (`main.tf`, `variables.tf`) | Core module change; its contract is pinned by protected CI files (`scripts/ci/integration_contract.json`, `st02_synthetic.py`) and `check_committed_values.py`, so it needs the authorized Core change and closure requalification |
| Release writer step | **Deferred CI change** (not written into the workflow candidate) | `cicd/github-actions/image-supply-chain.workflow-candidate.yml` | A job with `contents: write` and `pull-requests: write` (GitHub App or the default token, no PAT) that runs `release_lock.py record` (and `substitutions`/`render` for the GitOps controller in use) after a DEV build or a promotion and opens a pull request; never pushes to `main`. CI change: high-risk, Full CI, Owner decision |
| Release locks and tooling | Implemented on the branch | `kubernetes/apps/sample-api/releases/**`, `cicd/promotion/release_lock.py`, `test_release_lock.py` | B2/PR-C adoption |
| GitOps release wiring and notifications | Implemented on the branch | `kubernetes/gitops/flux/{kustomizations,notifications}.template.yaml`, `kubernetes/gitops/argocd/{application-sample-api,notifications}.template.yaml` | GitOps adoption; the managed Argo CD capability support for notifications is an external check |
| Artifactory promotion and deploy check | Implemented on the branch | `cicd/promotion/promote.py`, `test_promote.py`, `delivery_pipeline/buildspec-deploy.yml` | Same as pass 7 delivery |
| Impact map and Full CI step | Still missing the pass-6 to pass-8 paths (now also `infra/modules/backup_protection`, `cicd/promotion/release_lock.py`, `kubernetes/apps/sample-api/releases/**`, `kubernetes/platform-storage/volumesnapshotclass-ebs.template.yaml`, `kubernetes/gitops/*/notifications.template.yaml`) | impact map, offline CI workflow, expected counts | CI stage (deferred) |
| Ownership | 0007 regenerated in pass 8 for the new paths | `infra/catalog/ownership.json` | INT registration |
| Existing tests touched | Additive: `eks_cluster_addons_mock.tftest.hcl` (+2 runs), `test_promote.py` (+1 class, 3 tests); new suites `backup_protection_mock.tftest.hcl`, `test_release_lock.py` | — | Counts recorded in the CI stage |

## 9. Protected patch classification (pass 8)

Checked with `git apply --check` against the pass-8 HEAD (forward, then reverse to
detect integrated patches). Nothing was applied and no protected path was edited.

| Patch | Classification | Evidence | Next authority |
| --- | --- | --- | --- |
| 0001 impact map | CI_ALIGNMENT_DEFERRED | Applies, but lacks every pass-6 to pass-8 path; PR Safety CI fails closed on unmapped paths | CI stage: regenerate, then closure requalification |
| 0002 Full CI step | CI_ALIGNMENT_DEFERRED | Does not apply on top of 0001 on this HEAD (`scripts/ci/impact_map.json` hunk at line 620); counts predate passes 6-8 | CI stage: regenerate with 0001, 0006 and 0010 |
| 0004 firewall policy ARN | SOURCE_ALREADY_INTEGRATED | Reverse check applies (integrated in `9b989a8`); must not be applied again | PR-S S7 adoption |
| 0005 tfstate backend keys | SOURCE_ALREADY_INTEGRATED | Reverse check applies (`9b989a8`) | LR-TFSTATE adoption |
| 0006 provider locks (vault, artifactory) | APPROVAL_BLOCKED | Applies; lock files are protected closure paths | Closure requalification (with the CI set) |
| 0007 ownership writers | IMPLEMENTATION_PATCH_PREPARED | Applies; regenerated in pass 10 for the new paths (490 rules) | INT registration (`NOT_REGISTERED` otherwise) |
| 0008 architecture Karpenter wording | APPROVAL_BLOCKED | Applies; governance document | GOV decision |
| 0009 Core VPC inspection | SOURCE_ALREADY_INTEGRATED (source) / APPROVAL_BLOCKED (remainder) | The remaining hunk for `scripts/local-workflow/check_committed_values.py` applies | `scripts/local-workflow/**` change authority, closure requalification |
| 0010 historical count schema | CI_ALIGNMENT_DEFERRED | Applies; needed by 0002 | CI stage |
| 0011 STG/PROD mirror and runtime lock | IMPLEMENTATION_PATCH_PREPARED | Applies; protected local workflow | Protected-path authority with mutation tests |
| 0012 hardened developer access image | IMPLEMENTATION_PATCH_PREPARED | Applies; Core module and pinned checkers change together | Core developer-access change |
| 0013 artifact bucket noncurrent expiry | IMPLEMENTATION_PATCH_PREPARED | Applies (new in pass 8) | Core `s3_artifact_bucket` change |
| 0014 add-on image lock | IMPLEMENTATION_PATCH_PREPARED | Applies (new in pass 10) | RT-01 lock change with its companion CI changes |
| 0015 C3 workload contract | IMPLEMENTATION_PATCH_PREPARED | Applies (new in pass 10) | PR-C writer; Owner decision for the status |

No patch is SUPERSEDED or NOT_REQUIRED. SOURCE_IMPLEMENTATION_REQUIRED does not apply
either: every source-side change these patches need is integrated on the branch, and
what remains is protected, CI or approval-bound.

## 10. Pass 10 additions (not run)

No test, Terraform command, renderer or CI run was executed in pass 10. Every patch
below was checked only with `git apply --check` on the branch HEAD.

| Change | Form | Target files | Companion changes needed when applied |
| --- | --- | --- | --- |
| Add-on image lock (0014) | Patch | Protected image lock | The runtime check reads the lock sha into the runtime evidence (`image_lock_sha256`) and its mutation set, so the evidence is regenerated with the new lock (RT-01). The registry root creates one mirror repository per lock purpose, so its offline expectations gain eight repositories. The protected operator mirror script mirrors every lock entry, add-ons included; its tests need an add-on case. The renderer (`common.py`) and the validator (`validate.py`) already accept the optional add-on entries on the branch. |
| C3 workload contract (0015) | Patch + `docs/preimplementation/c3/m2a-workloads.candidate.json` | PR-C writer-owned contract files | `render_workloads.py` (branch) already validates the kinds and fails closed while the contract is `BLOCKED`. A C3 guard test that pins the inventory kind list needs the twelve kinds. |
| Release lock workflow | Candidate `cicd/github-actions/release-lock.workflow-candidate.yml`, to become a workflow under the protected workflow directory | Protected workflows | GitHub App (`RELEASE_APP_ID`, secret `RELEASE_APP_PRIVATE_KEY`), environments `release-dev/stg/prod` with required reviewers, variable `RELEASE_SETTINGS_JSON`, role `ECR_RELEASE_VERIFY_ROLE_ARN` (registry root output `github_release_role_arn`), no third-party action since pass 11 (GitHub App token from `cicd/github-actions/scripts/github-app-token.sh`), an impact map rule and the workflow safety checks |
| Image mirror workflow | Candidate `cicd/github-actions/image-mirror.workflow-candidate.yml` | Protected workflows | Environments `image-mirror-<env>`, variable `UPSTREAM_SIGNERS_JSON` (publisher identities from each project's official documentation), role output `github_mirror_role_arn`, skopeo and cosign from the digest-pinned images of `cicd/tool-images.lock.json` and the fail-closed `cicd/mirror/mirror-policy.json` (pass 11) |
| Image supply chain workflow | Candidate `cicd/github-actions/image-supply-chain.workflow-candidate.yml` (rewritten) | Protected workflows | Environments `image-publish` and `promote-<env>`; cosign and trivy from `cicd/tool-images.lock.json` (pass 11); impact map |
| Ownership 0007 | Patch regenerated (490 rules) | Catalog and its test | INT registration |
| Impact map 0001 / Full CI 0002 | Not regenerated in pass 10 (CI_ALIGNMENT_DEFERRED) | CI scripts, workflows, expected counts | New paths since pass 9: `infra/modules/{api_gateway_rest_private,redshift_serverless_warehouse}` with their tests (4 and 5 mock runs), `kubernetes/image-manifests/*` (8 add-on manifests), `kubernetes/tools/addon_values.py`, `kubernetes/gitops/vault/raft-snapshot.template.yaml`, `cicd/github-actions/*`, `cicd/promotion/*` (new tests), `docs/preimplementation/c3/**` |
| Pass 11 new paths | Not regenerated in pass 11 (CI_ALIGNMENT_DEFERRED; CI work is out of the pass 11 scope) | Impact map, Full CI, expected counts | `infra/modules/{saas_integration_role,datadog_integration,newrelic_integration,splunk_observability_integration,dynatrace_integration,sumologic_integration,splunk_platform_config,elastic_stack_config,pagerduty_service,grafana_alerting,solarwinds_observability_config,jfrog_platform_oidc}` with their mock tests, `infra/services/dev/ca-central-1/external-services` (new root, its State key and provider lock), `infra/modules/vault_platform_config/snapshot.tf`, `infra/modules/backup_protection` (new negative run), `cicd/{tool-images.lock.json,mirror/*,sonarqube/*,github-actions/scripts/*,promotion/apps.json}` (new unittest files `cicd/sonarqube/test_configure_project.py`, more `test_release_lock.py` cases), `images/dbt/*`, `kubernetes/apps/data-workloads/releases/*`, `kubernetes/gitops/flux/tenancy.parameters.json`, `kubernetes/platform-bootstrap/security/*artifactory*` and `registry-pull-credentials*`, `scripts/platform-bootstrap/render_flux_tenancy.py`. Wave plan: `docs/preimplementation/pass11-fulfillment.md` section 6 |

The credential-free CI and the release workflows stay separate: the candidates run
only on `workflow_dispatch` from `main` in protected GitHub environments, never on
`pull_request`, and the required check `PR Safety CI` is unchanged.
