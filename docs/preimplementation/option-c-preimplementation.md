# Architecture Option C — pre-implementation record (local branch)

**Status: PRE-IMPLEMENTATION ASSET.** Local branch `claude/preimpl-option-c-20261211`
from `main` `06a7e3e`. Code only: no `terraform init/validate/plan`, no tests, no CI,
no AWS access, no push or PR. Not reviewed, not adopted. This record changes no
MASTER POLICY, Owner decision, gate, completion decision or activation state.
Each commit is one independently adoptable unit.

Inputs: Architecture 01 (Production Target), Architecture 02 (EKS Platform
Reference) and the Technology Selection Matrix (22 rows), as revised 2026-12-11.

## Units and dependency order

| # | Unit | Paths | Depends on |
| --- | --- | --- | --- |
| 1 | Technology Selection module + DEV selection root | `infra/modules/technology_selection/`, `infra/services/dev/ca-central-1/technology-selection/` | — |
| 2 | Per-AZ Active-Active platform node groups | `infra/modules/eks_platform/` | — |
| 3 | Karpenter application NodePool / EC2NodeClass | `kubernetes/gitops/karpenter/` | 2 (node role, node SG) |
| 4 | Isolated DB subnets + endpoint candidates | `infra/modules/vpc/` | — |
| 5 | DB subnet group, DB SG, TLS parameter group | `infra/modules/database_access/` | 1 (engine), 4 (DB subnets) |
| 6 | Budgets / Cost Anomaly Detection | `infra/modules/cost_guardrails/`, `infra/services/dev/ca-central-1/cost-guardrails/` | — |
| 7 | Amazon Managed Grafana (Visualization ALT) | `infra/modules/managed_grafana/` | 1 (selection) |
| 8 | This record | `docs/preimplementation/` | — |

Second pass (2026-12-11), on top of units 1–8:

| # | Unit (commit subject) | Paths | Depends on |
| --- | --- | --- | --- |
| 9 | Network Firewall inspection tier + DynamoDB gateway endpoint | `infra/modules/vpc/inspection.tf`, `dynamodb_endpoint.tf` | 4 |
| 10 | Network root wiring + firewall endpoint output | `infra/services/dev/ca-central-1/network/extensions.tf`, `infra/modules/network_firewall/` | 4, 9 |
| 11 | `rds_postgres` parameter group input + database root wiring | `infra/modules/rds_postgres/`, `infra/services/dev/ca-central-1/database/` | 5 |
| 12 | EKS Pod Identity Agent add-on (optional) | `infra/modules/eks_platform/` | 2 |
| 13 | Karpenter controller IAM, interruption queue, Pod Identity (v1.15.4) | `infra/modules/karpenter_controller/`, `kubernetes/gitops/karpenter/` | 3, 12 |
| 14 | CloudWatch Observability add-on + AMP ingest identity | `infra/modules/cloudwatch_observability_addon/`, `infra/modules/amp_ingest_identity/`, `kubernetes/addons/prometheus/values-amp-remote-write.template.yaml` | 12 |
| 15 | Firehose SIEM / log analytics forwarder | `infra/modules/log_stream_forwarder/` | — |
| 16 | HashiCorp Vault alternative | `infra/modules/vault_aws_dependencies/`, `infra/modules/vault_platform_config/`, `kubernetes/gitops/vault/` | 12 |
| 17 | Flux CD alternative + Argo CD Application | `kubernetes/gitops/flux/`, `kubernetes/gitops/argocd/` | 13 |
| 18 | Kustomize sample application on the Karpenter pool | `kubernetes/apps/sample-api/` | 3, 17 |
| 19 | Strimzi, ECK, APM vendors, PagerDuty, Artifactory | `kubernetes/gitops/alternatives/`, `infra/modules/artifactory_repositories/` | 1 |
| 20 | Inactive CI/CD candidates | `cicd/` | — |
| 21 | Native mock test candidates (+ a forwarder fix) | `infra/modules/*/tests/*_mock.tftest.hcl` | 13–16 |
| 22 | Catalog statuses, naming tokens, CI change candidates | `infra/modules/technology_selection/`, `docs/deployment-configuration.md`, `docs/preimplementation/ci-change-candidates.md` | all |

## Decisions and reasons

1. **OR as validated strings, AND/OPTIONAL as booleans.** One variable per
   capability; `null` resolves to the environment default from the Matrix
   "Baseline / default" column and `docs/architecture-v2.md`. Values with no
   confirmed default (`log_analytics`, `ai_search`, `siem`) resolve to
   `unselected`. CONTEXT rows (Cosign/Checkov, OIDC/CodeBuild) get no selector.
2. **Selection is a typed reference, not an activation.** The resource-free root
   publishes `technology_selection_reference` (interface_version 1 + sha256), the
   same hand-off style as `network_reference`. `activation_permitted` is constant
   `false`; Closed Draft roots keep `configuration = null`.
3. **No invented integrations.** First pass: every non-AWS value was
   `reference_only`. Second pass: values with official, readable evidence were
   implemented (units 15–19); `splunk_appdynamics` (no maintained chart) and
   `sumo_logic_cloud_siem` (token in the endpoint URL) stay `reference_only`;
   New Relic and Splunk Observability Cloud are `preimplementation_blocked` (chart
   version known, values schema not confirmed); SolarWinds and BMC Helix stay
   OPTIONAL with no qualifying scope.
4. **Compute model.** Managed Node Groups are always-on platform capacity, active
   in every active AZ (`per_az_active_active`, STG/PROD); no hot-standby group.
   Application workers come from a tainted Karpenter NodePool. Karpenter never
   scales managed groups, so no two autoscalers own the same nodes. DEV keeps one
   managed group in one AZ (existing cost decision).
5. **Karpenter nodes reuse the EKS node role.** This keeps the single EC2_LINUX
   access entry created for the managed groups and matches
   `karpenter_prereqs` `node_profile.existing_node_role_name`.
6. **Database boundary outside the Closed Draft module.** `database_access`
   produces exactly the `subnet_group` and `security_group_ids` inputs that
   `rds_postgres` already takes, and fixes `rds.force_ssl = 1`. `rds_postgres`
   is not modified.
7. **Cost controls are detective.** Budget and anomaly alerts only; no budget
   action that stops resources.
8. **Managed Grafana is private-only.** VPC configuration and endpoint-only network
   access are required inputs; there is no public mode.
9. **Distributed inspection with two-phase routing.** Firewall subnets and their
   route tables (`0.0.0.0/0` to the same-AZ NAT) come first; private default routes
   and public return routes move to the firewall endpoint only for AZs listed in
   `inspection.firewall_endpoint_ids_by_az`, which the network-protection output
   `endpoint_ids_by_az` supplies. This breaks the cross-root cycle; NAT routes for
   inspected AZs are removed in the same change.
10. **EKS Pod Identity everywhere new.** Karpenter, the CloudWatch agent, AMP
    ingest and the Vault server use `pods.eks.amazonaws.com` trust with no static
    keys; associations are tagged as EKS sub-resources.
11. **Secrets stay approach A.** Firehose and every vendor agent read credentials at
    run time from Secrets Manager or a synced Kubernetes Secret. Integrations that
    would put a secret in Terraform (Sumo Logic URL token, Vault database root
    password) were not implemented.
12. **Existing Closed Draft modules keep ownership.** `amp_workspace`,
    `opensearch`, `firehose_stream`, `msk_cluster` and `argocd_capability` were not
    duplicated; new modules consume or complement them.
13. **CI changes are proposals.** Protected CI, count, ownership and lock files are
    unchanged; `ci-change-candidates.md` lists the data changes.

## Official evidence (read 2026-12-11)

| Topic | Source |
| --- | --- |
| Karpenter 1.15.4, Pod Identity, controller policies, interruption rules | karpenter.sh getting started; `aws/karpenter-provider-aws` v1.15.4 release and CloudFormation template |
| CloudWatch Observability add-on, Application Signals, Pod Identity from v3.1.0 | AWS CloudWatch User Guide (EKS add-on install, Application Signals on EKS) |
| AMP remote_write endpoint, SigV4, queue config | AWS AMP User Guide (ingest with Helm) |
| Firehose Splunk / HTTP endpoint, Secrets Manager, decompression | Amazon Data Firehose Developer Guide; Terraform `aws_kinesis_firehose_delivery_stream` |
| Vault awskms seal, Raft, Helm values, VSO API | developer.hashicorp.com Vault docs; `hashicorp/vault-helm` 0.35.0; VSO 1.6.2 API reference |
| Flux API versions | fluxcd.io GitRepository, OCIRepository, Kustomization, HelmRelease docs |
| Strimzi 1.3.1 (`kafka.strimzi.io/v1`, KRaft only) | strimzi.io deploying guide |
| DynaKube v1beta6, DatadogAgent v2alpha1 | Dynatrace DynaKube parameters; DataDog/datadog-operator configuration.v2alpha1 |
| Chart versions (ECK 3.6.0, Dynatrace 1.11.1, nri-bundle 9.0.3, splunk-otel-collector 0.166.0, Sumo 6.5.0, swo-k8s-collector 5.3.1) | vendors' GitHub release pages |
| Providers (AWS 6.75.0 latest / repo 6.72.0, Vault 5.14.0, Artifactory 12.11.14) | registry.terraform.io |

## Resolved in the second pass

- `rds_postgres` parameter group input and `database_access` wiring (unit 11).
- Network root passes `database_subnets`, `inspection` and the DynamoDB endpoint
  through `network_extensions` (interface_version 1); `network_reference` v1 is
  unchanged (unit 10).
- Tokens `budget`, `anomaly`, `grafana`, `firehose` added to
  `docs/deployment-configuration.md` §4 (unit 22).
- Firewall inspection tier, symmetric routing, DynamoDB gateway endpoint,
  `grafana-workspace` / `aps-workspaces` / `kinesis-firehose` allowlist entries (unit 9).
- CloudWatch Application Signals add-on with the documented configuration (unit 14).
- Karpenter controller identity, interruption handling and chart candidate (unit 13).

## Remaining blockers and Owner / reviewer decisions

Governance:
- AGENTS.md (MASTER POLICY v18.0) records implementation expansion as stopped. This
  branch exists only because the Owner directed a local draft; adopting any unit
  needs a new exact-scope Owner decision, PR, required CI and independent review.
- `docs/architecture-v2.md` still names Cluster Autoscaler; units 2, 3 and 13 need an
  Owner decision and a doc update.
- `karpenter_prereqs` (Closed Draft) and `karpenter_controller` must be reconciled.
- Vault BUSL-1.1 licence acceptance; Elastic licence tier; vendor contracts.

External dependencies (cannot be met in the repository):
- Real AWS values: account, add-on versions (`describe-addon-versions`), Network
  Firewall endpoint IDs, KMS key policies, backup bucket.
- Vendor endpoints, tenants and credentials (Splunk HEC, Elastic, Datadog, Dynatrace,
  PagerDuty, Artifactory, SonarQube), registered outside Terraform.
- Vault initialisation recovery keys / root token custody and a Vault provider token.
- An application image and Dockerfile; no application exists in the repository.

Not implemented on purpose:
- `vault_dynamic_credentials`, Sumo Logic forwarding (secret would enter State).
- AppDynamics (no maintained official chart), New Relic / Splunk Observability values
  (schema unconfirmed), SolarWinds / BMC Helix (no qualifying scope).
- STG/PROD roots (remote state is a later phase); OpenSearch index ownership split
  from A4; ECK shard allocation awareness.
- Karpenter-launched instances are tagged `managed = karpenter` (not Terraform-owned).

## Verification status

| Check | Status |
| --- | --- |
| terraform fmt / init / validate / test | NOT_RUN (code-only task; no Terraform binary in the session) |
| Native mock test candidates | WRITTEN, NOT_RUN (16 runs; see `ci-change-candidates.md`) |
| PR Safety CI / Full CI / Offline Contracts | NOT_RUN; expected to fail closed until the CI candidates are applied |
| Helm render / kustomize build / kubeconform | NOT_RUN |
| Emulator / AWS | NOT_TESTED (out of scope) |
| Chart / image digests | NOT_PINNED |

Next steps for adoption: per unit, apply the matching CI change candidates, run fmt,
validate and the affected native and mock tests, add native tests for the new `vpc`
and `eks_platform` inputs, review the offline plan for address stability (DEV must
show no change for units 2, 4, 9 and 12 with default inputs), pin chart and image
digests, then open a scoped PR with Owner approval.
