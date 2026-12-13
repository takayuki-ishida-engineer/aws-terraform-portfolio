# newrelic_integration (pre-implementation, pass 11)

This module holds New Relic's side of `apm = new_relic`. The in-cluster part is
`kubernetes/gitops/alternatives/apm/newrelic-values.template.yaml` (nri-bundle).

| Resource | Purpose |
| --- | --- |
| `module.role` | `<project>-<env>-role-newrelic`. It trusts only the supplied `newrelic_principal_arns`, with the New Relic account ID as external ID (New Relic documentation). It has a read-only action list instead of ReadOnlyAccess |
| `newrelic_cloud_aws_link_account` | Linked account in `PULL` mode |
| `newrelic_cloud_aws_integrations` | Polling of ALB, API Gateway, DynamoDB, Lambda, RDS, MSK and VPC (NAT gateways on, VPN off) |
| `newrelic_alert_policy` | One per environment, with incidents per condition |
| `newrelic_nrql_alert_condition` × 4 | Error percentage, p95 duration, failed dbt Job pods, container restarts |

## Effective configuration

| Setting | Value | Source | Reason |
| --- | --- | --- | --- |
| Collection mode | PULL | Module Fixed | Interim PULL candidate pending the O-24 Metric Streams implementation |
| Polling interval | 300 s | Module Default | Freshness against AWS API cost |
| Error % warning / critical | 2 / 5, 10 min, all points | Module Default | Portfolio SLO candidate |
| p95 warning / critical | 0.5 s / 1 s | Module Default | Portfolio SLO candidate |
| Aggregation | 60 s window, event flow, 120 s delay | Module Fixed | Recommended for APM event data with a steady flow |
| Violation time limit | 24 h | Module Fixed | Closes forgotten incidents |

External inputs:
- the New Relic account ID;
- `NEW_RELIC_API_KEY` (a user key) in the operator environment;
- notification workflows and destinations, configured in New Relic because they hold
  vendor keys.

NOT_VERIFIED:
- the `K8sJobSample.failedPods` and `K8sContainerSample.restartCountDelta` attribute
  names against the deployed nri-bundle.

## AWS connection ordering

The PULL account link depends on the complete role module,
including its read and explicit-deny policies. Terraform ordering alone
cannot guarantee IAM propagation or vendor access. The vendor principal,
API credentials and metric coverage require the approved vendor contract.
Runtime access remains NOT_VERIFIED.

## AWS wrapper and delegated configuration

The wrapper keeps AWS trust, role, linked account and polling integrations.
O-24 approves Metric Streams as the primary path. Batch 06 still needs
runtime authentication through Secrets Manager and non-overlapping polling.
Provider account binding to the external ID remains unverified. The child
can manage alerts independently of collection. Ingestion and metric scope
remain unverified for B07/B09.

The required `newrelic_principal_arns` has no default. Supply at least one
commercial AWS account root or role ARN. Check each principal against current
vendor documentation for the selected tenant and integration scope. ARN syntax
alone cannot establish trust. B06 must review link replacement and retain only
necessary complementary polling. A single
[`newrelic_config`](../newrelic_config/README.md) instance inherits the root's
default vendor provider. The wrapper passes through `alert_policy_id`.
AWS resource addresses and the root's M2a gate stay unchanged.

| Previous address | Address under `module.config` |
| --- | --- |
| `newrelic_alert_policy.this` | `module.config.newrelic_alert_policy.this` |
| `newrelic_nrql_alert_condition.this` | `module.config.newrelic_nrql_alert_condition.this` |

The `moved` blocks describe all instance keys within the same root and state.
No state operation has run here. Compatibility and replacement behavior
remain NOT_VERIFIED. Batch 12 must retain AWS and output assertions in
wrapper tests and move vendor resource assertions into child tests.
Catalog, impact mapping and lock alignment remain pending separate approval.
