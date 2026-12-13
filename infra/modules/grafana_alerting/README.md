# grafana_alerting (pre-implementation, pass 11)

This module configures Grafana: the self-managed instance or the Amazon Managed Grafana
workspace (`infra/modules/managed_grafana`).

| Resource | Purpose |
| --- | --- |
| `grafana_data_source` | `<project>-<env>-metrics`: AMP through the AMP plugin with the workspace credentials (SigV4), or the in-cluster Prometheus |
| `grafana_folder` | `<project>-<env>`, the home of dashboards and rules |
| `grafana_dashboard.application_slo` | Application SLO Dashboard in the existing environment folder, using the existing metrics data source |
| `grafana_rule_group` | 5xx ratio and p95 latency of `<project>-sample-api`, from Istio standard metrics |
| `grafana_contact_point` / `grafana_notification_policy` (optional) | Future encrypted alarm topic route, currently blocked |

## Effective configuration

| Setting | Value | Source | Reason |
| --- | --- | --- | --- |
| Evaluation interval | 60 s | Module Fixed | Grafana default granularity |
| Error ratio / p95 | 5 % / 1000 ms, for 10 min | Module Default | Portfolio SLO candidate |
| No-data state | OK | Module Fixed | A scaled-to-zero DEV workload does not page |
| Grouping | `alertname`, `environment`; wait 30 s, interval 5 min, repeat 4 h | Module Fixed | Grafana defaults with environment grouping |

## Selected metrics source

Project `visualization`, `metrics_storage` and `expected_scope` from trusted
selection and scope metadata. The provider uses the selected endpoint and
external operator `GRAFANA_AUTH`. Never place credentials in Terraform.

| Visualization | Metrics storage | Single datasource |
| --- | --- | --- |
| Self-managed | Local Prometheus | Same-cluster Service with explicit port, no AMP identity |
| Self-managed | AMP | AMP plugin with the B07C-1 query identity |
| Amazon Managed Grafana | AMP | AMP plugin with the AWS workspace role |
| Amazon Managed Grafana | Local Prometheus | BLOCKED_PRIVATE_PROMETHEUS_ROUTE pending approved private TLS routing and implementation |

AMP requires the selected workspace ARN, matching region and exact query URL.
Use default authentication and POST. No local buffer fallback, CloudWatch
substitution, static credentials or competing Helm provisioning. B10 must
attest same-generation endpoint provenance and cluster membership. B11 must
verify provider 5.2.0, application, plugin, credential chain and API support.
ADOT-only ingestion remains blocked.

Keep `sns_topic_arn` null (SNS_NOTIFICATION_BINDING_PENDING). Require a
separately approved same-scope topic, KMS key, publisher, topic and key
permissions and exclusive PagerDuty/BMC/Alertmanager routing. Existing SNS
addresses remain reserved. No delivery, deletion or migration is authorized.

## Application SLO Dashboard

The UID is `slo-` followed by the first 32 hexadecimal digits of SHA-256
over `<project>-<environment>/application-slo`. The module exports it as
`application_slo_dashboard_uid`. Both time series reuse the alert rules'
PromQL. HTTP 5xx ratio uses `percentunit` for the raw 0–1 ratio. HTTP p95
latency uses milliseconds. Missing data stays missing. These measurements
alone cannot establish SLO compliance.

The existing `dashboards/kubernetes-workloads.json` remains a separate asset.
The dashboard uses legacy schema 39 and `overwrite = false`. Ownership,
provider update behavior, server compatibility and AMP plugin queries remain
NOT_VERIFIED. Organization-wide notification policy and SNS routing are
unchanged. Self-managed Helm deployment, AMP IAM and effective selection
remain separate work.

## Ownership

The wrapper owns the AMP or in-cluster Prometheus data source and any SNS
contact point and notification policy. The policy covers the organization.
Confirm a single policy owner before activation to avoid competing routes.
[The SLO module](../grafana_slo_config/README.md) owns the folder, dashboard
and rule group. The wrapper preserves its inputs and forwards both folder
and dashboard UIDs alongside the data source UID. The three moved blocks
describe same-state address changes only. No migration is authorized.
Use a dedicated telemetry scope for each project, environment and cluster.
