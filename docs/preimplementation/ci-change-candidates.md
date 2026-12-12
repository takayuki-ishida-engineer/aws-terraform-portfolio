# CI change candidates for the Option C pre-implementation branch

**Status: CANDIDATE PATCHES, NOT APPLIED AND NOT RUN.** No protected file was edited
on this branch. The patches under [`ci-patches/`](ci-patches/) were generated from
read-only copies of the protected files and checked only with `git apply --check`
against scratch copies (all apply in order 0001, 0002, 0004, 0005, 0006, 0007, 0008
to `main` `06a7e3e`; there is no 0003). Applying them is a
CI change: high-risk, FULL mode, independent review and Owner merge approval. Counts
come from the committed test files, never from a CI run. No existing count, check,
mutation or protection is reduced.

## 1. Patches

| Patch | Files | Purpose |
| --- | --- | --- |
| [`0001-impact-map.patch`](ci-patches/0001-impact-map.patch) | `scripts/ci/impact_map.json` | Makes `impact.py check` pass on the branch tree: 19 new configurations in `planned_configurations`, a `preimplementation-candidates` rule for `cicd/**` and `docs/preimplementation/**`, and `high_risk.terraform-security-boundary` regenerated (15 → 31 files) |
| [`0002-full-ci-preimplementation-step.patch`](ci-patches/0002-full-ci-preimplementation-step.patch) | `.github/workflows/terraform-offline-ci.yml`, `scripts/ci/impact_map.json`, `tests/expected-counts.json`, `scripts/ci/expected_counts.py` | Optional: a Full CI step `preimplementation_drafts` that runs the new mock tests (23 configurations, 113 runs), plus its summary row, step registration and reviewed counts |
| [`0004-network-firewall-policy-arn.patch`](ci-patches/0004-network-firewall-policy-arn.patch) | `infra/modules/network_firewall/main.tf.json`, `infra/services/dev/ca-central-1/network-protection/main.tf.json` | Lets the Closed Draft firewall take `firewall_policy_arn` from `network_firewall_policy`; the fixture gate stays exact (PR-S S7) |
| [`0005-tfstate-backend-keys.patch`](ci-patches/0005-tfstate-backend-keys.patch) | `infra/services/dev/ca-central-1/tfstate/main.tf` and its two tests | One DEV State key per S3-capable catalog root (6 → 19) (LR-TFSTATE) |
| [`0006-provider-locks-vault-artifactory.patch`](ci-patches/0006-provider-locks-vault-artifactory.patch) | new `vault-config` and `artifactory` `.terraform.lock.hcl` | gpg-verified zh hashes and the linux_amd64 h1 for hashicorp/vault 5.14.0 and jfrog/artifactory 12.11.14; needed by the vault/jfrog rows of 0002 |
| [`0007-ownership-preimplementation-writers.patch`](ci-patches/0007-ownership-preimplementation-writers.patch) | `infra/catalog/ownership.json`, `infra/modules/context/tests/test_int00_contracts.py` | 29 CANDIDATE writer rules for the branch paths without a writer (431 → 460 rules) and the updated pinned digest (INT) |
| [`0008-architecture-v2-karpenter.patch`](ci-patches/0008-architecture-v2-karpenter.patch) | `docs/architecture-v2.md` | Replaces the Cluster Autoscaler wording with the Karpenter application NodePool model (GOV design decision) |

Apply in order from the repository root, then regenerate the PR Safety workflow (it
is generated, so it is not hand-patched):

```bash
git apply docs/preimplementation/ci-patches/0001-impact-map.patch
```

```bash
git apply docs/preimplementation/ci-patches/0002-full-ci-preimplementation-step.patch
```

```bash
python3 scripts/ci/pr_safety_workflow.py --write
```

0004 to 0008 are independent of each other and of the CI step, each owned by the unit
named in the table; apply each with `git apply` only under that unit's authorization.

## 2. What 0001 changes and why

- **Configurations.** `impact.py` requires every directory under `infra/` with `.tf`
  or `.tf.json` files to be a fixed or planned configuration. The branch adds 15
  modules (`network_firewall_policy`, `opensearch_serverless_collection`, `amp_ingest_identity`, `artifactory_repositories`,
  `cloudwatch_observability_addon`, `cost_guardrails`, `database_access`,
  `karpenter_controller`, `log_stream_forwarder`, `managed_grafana`,
  `network_firewall_rule_group`, `technology_selection`, `vault_aws_dependencies`,
  `vault_platform_config`, `workload_identity`) and 4 DEV roots (`artifactory`,
  `cost-guardrails`, `technology-selection`, `vault-config`). They are added with no
  step (`[]`), like the existing draft modules.
- **Unmapped paths.** `impact.py check` requires every tracked file to be mapped.
  `cicd/**` (tool configuration and a workflow candidate outside `.github`) and the
  non-Markdown files in `docs/preimplementation/**` (these patches and the pin
  verifier) get a rule with no step. Adopting any of them into `.github/**`,
  `scripts/ci/**` or `tests/**` stays a separate high-risk CI change.
- **Security-boundary list.** Regenerated with the same expression and glob rules as
  `impact.py` (`resource`/`data` of `terraform_security_types`, or a `provider` /
  `backend` block, minus files already covered by another high-risk category). Added:
  the new IAM, Pod Identity, EKS add-on, security group and provider files, plus
  `infra/modules/eks_platform/storage.tf` and the three earlier VPC extension files
  (`database_subnets.tf`, `dynamodb_endpoint.tf`, `inspection.tf`). Nothing removed.
  Every PR that touches these files selects FULL mode.

## 3. What 0002 changes and why

- **Step.** `preimplementation_drafts` runs after `storage_after_modules`, so the fixed
  twenty-two-configuration provider-sharing check is unchanged, and before the summary.
  For each listed configuration it runs `terraform init -backend=false
  -lockfile=readonly`, `terraform validate` and `terraform test -json`, and requires
  a single passing test summary whose pass count equals the `run` blocks in the test
  files. AWS-only modules and the cost-guardrails root reuse the reviewed AWS 6.72.0
  platform lock (as the `registry` step does); the three existing draft roots use
  their committed locks and only their `preimpl_*` test file (`-filter`), so the
  `q1g_draft_contract` tests stay with `integration_contracts`.
- **Counts.** New suite `preimplementation_drafts`: 23 configurations, 113 native
  tests. Adding a suite changes `expected_counts.py` `SCHEMA` (a CI logic change).
- **Vault and JFrog rows.** `vault_platform_config`, `artifactory_repositories` and
  the `vault-config` and `artifactory` roots run with the locks of 0006 (lock modes
  `vault`, `jfrog` and `own`); without 0006 those rows fail closed at `test -f`.

## 4. Changes deliberately not proposed

- **`kubernetes/dependencies.lock.json`, `kubernetes/images.lock.json`.** The
  renderer records `image_lock_sha256` and every lock chart's sha256 in the runtime
  evidence (runtime contract v5), and `check_runtime.py` compares that set. Adding
  add-on or GitOps charts there would change the platform runtime contract and need
  vendored archives. The pins stay in
  [`kubernetes/gitops/pins.preimplementation.json`](../../kubernetes/gitops/pins.preimplementation.json),
  verified by the candidate tool
  [`ci-patches/tools/verify_pins.py`](ci-patches/tools/verify_pins.py) (`check`,
  `fetch`, `verify-archive`; offline tests in `test_verify_pins.py`, not run). A
  separate add-on lock with vendored archives is a later supply-chain change.
- **`infra/catalog/directories.json`.** It lists the 20 release-scope roots (7 Core,
  13 Closed Draft) and is digest-pinned by `test_int00_contracts.py`. The four new
  DEV roots are pre-implementation roots outside that scope; adding them is an Owner
  scope decision. Writer rules for the branch paths are in 0007.
- **FU registration (`tests/verification.d/`, `tests/expected-counts.d/`).** These
  bind trusted, independently qualified registrations; no new FU is created here.
- **`scripts/ci/integration_contract.json`.** It records blob IDs of the integration
  closure at its own base. If the CI run shows that the closure check binds the
  current blobs of the patched files, record that as a corrective follow-up.

## 5. Known follow-ups in the CI cycle (not verified here)

- `scripts/ci/test_ci.py` may assert the exact Full CI step list or summary rows; if
  so, add `preimplementation_drafts` there in the same CI change.
- `pr-safety-ci.yml` must be regenerated after 0002 and checked with
  `python3 scripts/ci/pr_safety_workflow.py --check`.
- `terraform fmt -check`, `terraform validate` and every new mock test are NOT_RUN
  (no Terraform binary in the authoring environment, and tests were not to be run).
  Expect corrections in the first CI cycle.
