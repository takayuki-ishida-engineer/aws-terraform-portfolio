# CI change candidates for the Option C pre-implementation branch

**Status: PROPOSAL ONLY.** None of these protected or governance files was edited on
this branch: `scripts/ci/impact_map.json`, `tests/expected-counts.json`,
`infra/catalog/ownership.json`, `kubernetes/dependencies.lock.json`,
`kubernetes/images.lock.json`. Each change below is a CI change (high-risk, Full CI
required) to be made by the authorized writer together with the code it covers.
Nothing was run: the counts below are counted from the committed test files, never
from a CI run, and no existing count, check or mutation is reduced.

## 1. Expected PR Safety CI result without these changes

PR Safety CI fails closed on this branch as it stands, which is the intended guard:
- `cicd/**` is a new top-level path with no impact-map rule (unmapped path).
- New modules under `infra/modules/` are absent from `configurations` /
  `planned_configurations`.
- `kubernetes/**` maps to `kubernetes_runtime` and `kubernetes_runtime_plan`; the new
  manifests and chart candidates are not in the pinned render inputs, so those steps
  are expected to report unpinned or unknown inputs.
- IAM, KMS, security group, routing and Network Firewall changes are security
  boundary content, so the verdict is expected to be REQUIRED - FULL MODE.

## 2. `scripts/ci/impact_map.json`

Add to `planned_configurations` (parse, fmt and validate, with native tests once a
step runs them):

```json
{
  "infra/modules/technology_selection": [],
  "infra/modules/cost_guardrails": [],
  "infra/modules/managed_grafana": [],
  "infra/modules/database_access": [],
  "infra/modules/karpenter_controller": [],
  "infra/modules/cloudwatch_observability_addon": [],
  "infra/modules/amp_ingest_identity": [],
  "infra/modules/log_stream_forwarder": [],
  "infra/modules/vault_aws_dependencies": [],
  "infra/modules/vault_platform_config": [],
  "infra/modules/artifactory_repositories": []
}
```

Add to `configurations` for the two new DEV roots, mirroring existing resource-free
roots: `infra/services/dev/ca-central-1/technology-selection` and
`infra/services/dev/ca-central-1/cost-guardrails` with `committed_values`.

Add a rule, and list the path as high-risk `ci` because it holds a workflow
candidate:

```json
{
  "id": "cicd-candidates",
  "paths": ["cicd/**"],
  "exclude": ["**/*.md"],
  "steps": [],
  "reason": "Inactive workflow and scanner configuration candidates; covered by the always-on workflow safety, secret scan and real-operation guards. Adoption into .github/workflows is a separate CI change."
}
```

`vault_platform_config` needs the `hashicorp/vault` provider and
`artifactory_repositories` needs `jfrog/artifactory`: `terraform init` in the offline
validation needs both providers mirrored and a `.terraform.lock.hcl` per module
(lock files are protected and were not created here).

## 3. `tests/expected-counts.json`

Add one suite for the new native mock tests (counts from the committed `run` blocks):

```json
"preimplementation_modules": {
  "native_tests": 16,
  "positive_plans": 8,
  "negative_cases": 8
}
```

| Test file | runs | positive | negative |
| --- | --- | --- | --- |
| `karpenter_controller/tests/karpenter_controller_mock.tftest.hcl` | 4 | 2 | 2 |
| `cloudwatch_observability_addon/tests/cloudwatch_observability_mock.tftest.hcl` | 3 | 2 | 1 |
| `amp_ingest_identity/tests/amp_ingest_identity_mock.tftest.hcl` | 3 | 1 | 2 |
| `log_stream_forwarder/tests/log_stream_forwarder_mock.tftest.hcl` | 4 | 2 | 2 |
| `vault_aws_dependencies/tests/vault_aws_dependencies_mock.tftest.hcl` | 2 | 1 | 1 |

The existing `network` and `eks_platform` suites keep their counts; the units that
edit `infra/modules/vpc` and `infra/modules/eks_platform` add inputs with `null` / `{}`
defaults, and their native tests for the new inputs are still to be written
(increase only). Mutation inventories for the new modules are not proposed yet.

## 4. `infra/catalog/ownership.json`

New DIRECTORY entries (status `CANDIDATE`, `allow_delete false`, `EXCLUSIVE`) for:
`infra/modules/{technology_selection,cost_guardrails,managed_grafana,database_access,karpenter_controller,cloudwatch_observability_addon,amp_ingest_identity,log_stream_forwarder,vault_aws_dependencies,vault_platform_config,artifactory_repositories}`,
`infra/services/dev/ca-central-1/{technology-selection,cost-guardrails}`,
`kubernetes/gitops/{karpenter,vault,flux,argocd,alternatives}`, `kubernetes/apps`,
`cicd`. The owner and FU assignment is a governance decision and is not proposed.

## 5. Kubernetes locks

For each chart adopted from `kubernetes/gitops/*/chart.candidate.json` and
`alternatives.candidate.json`: record the chart blob SHA-256, the rendered manifest
SHA-256 and every image digest (per platform) in `kubernetes/dependencies.lock.json`
and `kubernetes/images.lock.json` from an observed registry read, with provenance as
the existing entries do.

## 6. Test registration and inventory

Existing mock tests are registered per functional unit in `tests/verification.d/*.json`
and inventoried in `scripts/ci/main_fu_draft_inventory.json`. The new test files are not
registered there; an inventory check that requires every `*.tftest.hcl` to be listed is
expected to fail until the files are registered with their FU (a governance decision).

## 7. Overlap with existing Closed Draft modules

- `infra/modules/firehose_stream` (Closed Draft) is an `extended_s3` data-lake stream;
  `log_stream_forwarder` is the SIEM / log analytics path (Splunk or HTTP endpoint). The
  two do not share resources; consolidating them is a reviewer decision.
- `infra/modules/amp_workspace` (Closed Draft) keeps owning the AMP workspace;
  `amp_ingest_identity` only grants `aps:RemoteWrite` to it.
- `infra/modules/opensearch` (Closed Draft) stays the `amazon_opensearch` /
  `amazon_opensearch_service` implementation; no second OpenSearch module was written.
- `infra/modules/karpenter_prereqs` (Closed Draft) and `karpenter_controller` must be
  reconciled (node profile versus controller identity) before both are adopted.
