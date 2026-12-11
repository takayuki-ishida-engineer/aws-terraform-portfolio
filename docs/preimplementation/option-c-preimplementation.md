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
3. **No invented integrations.** Dynatrace, New Relic, Splunk Observability Cloud,
   Splunk AppDynamics, Elastic, Splunk, Sumo Logic, Flux CD, JFrog, Vault,
   self-managed Kafka, SolarWinds and BMC Helix are selectable values with status
   `reference_only`; no module, chart or agent configuration was written for them.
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

## Open items (Owner / reviewer decisions)

- `docs/architecture-v2.md` names Cluster Autoscaler for managed-node scaling and
  "no concurrent Karpenter ownership". Unit 2/3 move managed groups to fixed
  platform capacity plus Karpenter for applications; adopting this needs an Owner
  decision and a doc update.
- Environment defaults inferred from the Matrix: STG `metrics_storage =
  self_managed_prometheus` (the Matrix states only the PROD AMP default).
- `rds_postgres` has no parameter group input; wiring `database_access`
  `parameter_group_name` changes a Closed Draft module.
- `network_reference` v1 does not carry DB subnets; the network root does not yet
  pass `database_subnets`.
- New resource-type tokens `budget`, `anomaly`, `grafana` and the `rds-subnets` /
  `rds-params` purposes are not yet in `docs/deployment-configuration.md` §4.
- Karpenter-launched instances are tagged `managed = karpenter` (not Terraform-owned).
- Not implemented: firewall / inspection subnet tier and symmetric routing,
  DynamoDB gateway endpoint, `grafana-workspace` endpoint in the vpc allowlist,
  STG/PROD roots (remote state is a later phase), CloudWatch Application Signals
  add-on configuration (schema not verified here), log-analytics / AI-search
  OpenSearch domains and their index ownership split from A4.

## Verification status

| Check | Status |
| --- | --- |
| terraform fmt / init / validate / test | NOT_RUN (code-only task) |
| PR Safety CI / Full CI / Offline Contracts | NOT_RUN |
| Emulator / AWS | NOT_TESTED (out of scope) |
| Closure pins | Unit 2 and 4 edit existing `eks_platform` and `vpc` files; existing hash pins, expected counts or mutation inventories may need updates before CI can pass |

Next steps for adoption: per unit, run fmt/validate and the affected native and
mock tests, add native tests for the new inputs (topology, database subnets,
allowlist, selection rules), review the plan for address stability (DEV must
show no change for units 2 and 4), then open a scoped PR with Owner approval.
