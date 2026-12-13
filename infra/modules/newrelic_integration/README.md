# newrelic_integration (pre-implementation, pass 11)

This module holds New Relic's side of `apm = new_relic`. The in-cluster part is
`kubernetes/gitops/alternatives/apm/newrelic-values.template.yaml` (nri-bundle).

| Resource | Purpose |
| --- | --- |
| `module.role` | `<project>-<env>-role-newrelic`. It trusts the New Relic AWS account `754728514883`, with the New Relic account ID as external ID (New Relic documentation). It has a read-only action list instead of ReadOnlyAccess |
| `newrelic_cloud_aws_link_account` | Linked account in `PULL` mode |
| `newrelic_cloud_aws_integrations` | Polling of ALB, API Gateway, DynamoDB, Lambda, RDS, MSK and VPC (NAT gateways on, VPN off) |
| `newrelic_alert_policy` | One per environment, with incidents per condition |
| `newrelic_nrql_alert_condition` × 4 | Error percentage, p95 duration, failed dbt Job pods, container restarts |

## Effective configuration

| Setting | Value | Source | Reason |
| --- | --- | --- | --- |
| Collection mode | PULL | Module Fixed | PUSH needs a Firehose stream that carries the license key (a secret in state) |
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
