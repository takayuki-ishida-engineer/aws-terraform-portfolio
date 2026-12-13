# grafana_alerting (pre-implementation, pass 11)

This module configures Grafana: the self-managed instance or the Amazon Managed Grafana
workspace (`infra/modules/managed_grafana`).

| Resource | Purpose |
| --- | --- |
| `grafana_data_source` | `<project>-<env>-metrics`: AMP through the AMP plugin with the workspace credentials (SigV4), or the in-cluster Prometheus |
| `grafana_folder` | `<project>-<env>`, the home of dashboards and rules |
| `grafana_rule_group` | 5xx ratio and p95 latency of `<project>-sample-api`, from Istio standard metrics |
| `grafana_contact_point` / `grafana_notification_policy` (optional) | SNS on the encrypted alarm topic, using the workspace credentials |

## Effective configuration

| Setting | Value | Source | Reason |
| --- | --- | --- | --- |
| Evaluation interval | 60 s | Module Fixed | Grafana default granularity |
| Error ratio / p95 | 5 % / 1000 ms, for 10 min | Module Default | Portfolio SLO candidate |
| No-data state | OK | Module Fixed | A scaled-to-zero DEV workload does not page |
| Grouping | `alertname`, `environment`; wait 30 s, interval 5 min, repeat 4 h | Module Fixed | Grafana defaults with environment grouping |

External inputs:
- `GRAFANA_URL` and a service account token (`GRAFANA_AUTH`) in the operator
  environment;
- the AMP workspace URL and SNS topic ARN, from the observability root.
  For `kind = amp`, `metrics_source.region` must match the Region in the workspace URL.
  Both values are non-secret inputs. This source-level input contract leaves the
  SigV4 connection NOT_VERIFIED.
