# newrelic_integration (pre-implementation, pass 11)

This module holds New Relic's side of `apm = new_relic`. The in-cluster part is
`kubernetes/gitops/alternatives/apm/newrelic-values.template.yaml` (nri-bundle).

| Resource | Purpose |
| --- | --- |
| `module.role` | `<project>-<env>-role-newrelic`. It trusts only the supplied `newrelic_principal_arns`, with the New Relic account ID as external ID (New Relic documentation). It has a read-only action list instead of ReadOnlyAccess |
| `newrelic_cloud_aws_link_account` | Independent PULL and PUSH links sharing the read role |
| `newrelic_cloud_aws_integrations` | VPC inventory only, NAT gateway and VPN collection disabled |
| `newrelic_alert_policy` | One per environment, with incidents per condition |
| `newrelic_nrql_alert_condition` × 4 | Error percentage, p95 duration, failed dbt Job pods, container restarts |

## Effective configuration

| Setting | Value | Source | Reason |
| --- | --- | --- | --- |
| Collection mode | Primary Metric Streams PUSH and VPC-only PULL | Module Fixed | O-24 |
| polling_interval_seconds | 900 s (previously 300) | Module Fixed | 15-minute inventory interval |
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

Each account link depends on the complete role module,
including its read and explicit-deny policies. Terraform ordering alone
cannot guarantee IAM propagation or vendor access. The vendor principal,
API credentials and metric coverage require the approved vendor contract.
Runtime access remains NOT_VERIFIED.

## AWS wrapper and delegated configuration

The required metric_stream object supplies include_filters (namespace to
metric name set, empty set means entire namespace), backup_bucket_arn,
transport kms_key_arn, license_secret_arn and optional license_secret_kms_key_arn
(null for AWS-managed Secrets Manager encryption). Firehose retrieves the
externally registered license at runtime. Namespace filters cover an AWS
account and region across environments. Review scope and costs before creation.

linked_account_id retains the PULL link. metric_stream_linked_account_id
identifies the separate PUSH link. metric_stream_candidate reports AWS stream
and role ARNs, namespaces and tenant region. Neither link proves ingestion.
Review existing state and all account links before any apply. Most link changes
and integration linked ID changes can cause replacement. Separately authorize
stopping prior covered polling, cutover and downtime. Confirm the data path
and prevent duplicate collection. No automatic switch, dual collection,
adoption, import or migration is authorized.

The [AWS adapter](../newrelic_metric_stream/README.md) receives the AWS
metric_stream.account_id and region (the sole aws_regions entry), plus
newrelic_region (US or EU). newrelic_account_id is the vendor account.
Confirm both links, provider and alert account identity in B09/B11.
The read list retains compatibility actions and adds Config and VPC
metadata reads. B11 must review least privilege and compatibility.
Provider account binding to the external ID remains unverified. The child
can manage alerts independently of collection. Ingestion and metric scope
remain unverified for B07/B09.

The required `newrelic_principal_arns` has no default. Supply at least one
commercial AWS account root or role ARN. Check each principal against current
vendor documentation for the selected tenant and integration scope. ARN syntax
alone cannot establish trust. A single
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
