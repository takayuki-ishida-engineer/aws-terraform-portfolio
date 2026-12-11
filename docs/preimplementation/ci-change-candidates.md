# CI change candidates for the Option C pre-implementation branch

**Status: CANDIDATE PATCHES, NOT APPLIED AND NOT RUN.** No protected file was edited
on this branch. The patches under [`ci-patches/`](ci-patches/) were generated from
read-only copies of the protected files and checked only with `git apply --check`
against scratch copies (both apply in order to `main` `06a7e3e`). Applying them is a
CI change: high-risk, FULL mode, independent review and Owner merge approval. Counts
come from the committed test files, never from a CI run. No existing count, check,
mutation or protection is reduced.

## 1. Patches

| Patch | Files | Purpose |
| --- | --- | --- |
| [`0001-impact-map.patch`](ci-patches/0001-impact-map.patch) | `scripts/ci/impact_map.json` | Makes `impact.py check` pass on the branch tree: 17 new configurations in `planned_configurations`, a `preimplementation-candidates` rule for `cicd/**` and `docs/preimplementation/**`, and `high_risk.terraform-security-boundary` regenerated (14 → 29 files) |
| [`0002-full-ci-preimplementation-step.patch`](ci-patches/0002-full-ci-preimplementation-step.patch) | `.github/workflows/terraform-offline-ci.yml`, `scripts/ci/impact_map.json`, `tests/expected-counts.json`, `scripts/ci/expected_counts.py` | Optional: a Full CI step `preimplementation_drafts` that runs the new mock tests, plus its summary row, step registration and reviewed counts |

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

## 2. What 0001 changes and why

- **Configurations.** `impact.py` requires every directory under `infra/` with `.tf`
  or `.tf.json` files to be a fixed or planned configuration. The branch adds 13
  modules (`amp_ingest_identity`, `artifactory_repositories`,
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
- **Counts.** New suite `preimplementation_drafts`: 16 configurations, 72 native
  tests. Adding a suite changes `expected_counts.py` `SCHEMA` (a CI logic change).
- **Not covered.** `vault_platform_config`, `artifactory_repositories` and the
  `vault-config` and `artifactory` roots need `hashicorp/vault` and
  `jfrog/artifactory` provider lock files (protected paths, generated with
  `terraform providers lock` and reviewed). Their 15 test runs are written but not in
  the step until those locks exist.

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
- **`infra/catalog/directories.json` and `ownership.json`.** The catalog is
  digest-pinned by `test_int00_contracts.py` and lists the 20 release-scope roots
  (7 Core, 13 Closed Draft). The four new DEV roots are pre-implementation roots
  outside that scope; adding them is an Owner scope decision, not a CI change.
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
