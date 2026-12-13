# Grafana application SLO configuration

The caller supplies an existing Grafana provider and a scoped PromQL data
source. This module owns the environment folder, application dashboard and
rule group. Data source setup, credentials and notification routing belong
to the caller. Only one writer may manage these objects per organization.

| Input | Contract |
| --- | --- |
| `project`, `environment` | Required project token and dev, stg or prod |
| `metrics_datasource` | Required nonblank string UID (`uid`) and `type` of `prometheus` or `grafana-amazonprometheus-datasource` |
| `thresholds` | Optional object, default `{}`. Error ratio 0.05 (strictly between 0 and 1), positive p95 latency 1000 ms and duration `10m` (digits plus s, m or h) |

Supply Istio request counts and duration histogram buckets in milliseconds
for `<project>-sample-api` in `<project>-app`. The caller must isolate the
project, environment and cluster. Workload names alone cannot isolate shared
cross-cloud data. Avoid duplicate tenant names and UIDs across states.

The read-only schema 39 dashboard uses the same PromQL as both rules,
displays the 5xx fraction and p95 milliseconds over six hours and disables
overwrite. Its UID uses `slo-` and 32 hash digits derived from project and
environment. Every 60 seconds the rules query, reduce to the last value
and compare with the threshold. No data yields OK and execution errors
yield Error. Outputs are `folder_uid` and `application_slo_dashboard_uid`.
Provider, plugin, metric scope and runtime behavior remain NOT_VERIFIED.
