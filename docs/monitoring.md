# Monitoring, reports and maintenance of PROD

Who collects what is fixed in [signal-owners.json](../infra/catalog/signal-owners.json), alarms in
[alarm-catalog.json](../infra/catalog/alarm-catalog.json), routes in [event-routes.json](../infra/catalog/event-routes.json),
runbooks in [runbooks.json](../infra/catalog/runbooks.json). Everything here is Source. No alarm, report, patch or check ran.

## Application scope

The table below describes the two infrastructure profiles. For a selected sample-api candidate,
the application_routes map replaces the profile trace row for that workload only. The default
trace exporter must not run alongside the selected route. A Datadog SIEM choice does not select
Datadog APM. ADOT availability alone does not select Java injection.

The release projection binds one route to the application namespace and workload. Only CloudWatch
Application Signals selects managed injection. Only Dynatrace selects OneAgent. Each other route
selects one named ADOT resource. The infrastructure baseline remains free of automatic injection.
All application routes remain blocked pending a trusted handoff and review of the combined render.

## One signal, one way

1. A metric alarm, a log query, a cluster alert, a finding or a failed job reaches the operations bus or the security queue.
2. The intake writes one record. A repeated, suppressed or old signal is recorded only.
3. People get one message per group of alarms, not one per metric. During a maintenance the messages stop and the records do not.
4. A person decides. Repairs run only through [approved operations](approved-operations.md).

| Profile | Traces | Objectives | Everything else |
| --- | --- | --- | --- |
| AWS native | ADOT to X-Ray | not managed, alarms for errors and latency | CloudWatch, Prometheus, Grafana |
| Datadog | ADOT to Datadog | Datadog Operator: one objective, one burn rate alarm | the same as AWS native |

Datadog gets no logs, no node metrics and no cluster metrics. The Agent holds the API key only; the Operator has an own Secret
with the application key, because it writes the monitors. Terraform creates no Datadog monitor in PROD.

## Parts

| Part | Module | File (gate) |
| --- | --- | --- |
| Alarm groups, log filters, log anomalies | `operations_alarms` | `observability/monitoring.tf` |
| Checks from outside | `service_canaries`, `ops/canaries/canary.js` | `observability/monitoring.tf` |
| Raw archive of logs | `log_archive_delivery`, `ops/log_archive/read_archive.py` | `observability/monitoring.tf` |
| Metrics store, X-Ray role | `metrics_workspace` | `observability/monitoring.tf` |
| Cluster alerts | `cluster_alert_route`, `kubernetes/addons/prometheus/` | `observability/monitoring.tf` |
| Kubernetes events | `kubernetes/addons/k8s-events/collector.template.yaml` | bootstrap |
| Log queries, reports, image impact | `operations_reports` | `ops-automation/operations-reports.tf` |
| Patch window | `host_patching` | `ops-automation/host-patching.tf` |
| Size schedules | `capacity_schedule` | `ec2-service/capacity-schedule.tf` |
| Sign-in to Grafana | `dashboard_sign_in` | `access/operator-sign-in.tf` |

## A log that stops

A log that never arrives looks like a quiet service. Three signals tell the difference: the control plane log of the cluster
has an alarm for missing records, the raw archive has alarms for late and failed writes, and the workflow service has an alarm
for a missing heartbeat. The logs of brokers, jobs, search and streams may be empty for hours when nothing happens. Their
absence raises no alarm; read their delivery back after every change of a log group, its key or its right.

## Report

The report names waiting decisions, operations without a final state, images to rebuild and two times. The time to detect uses
only signals with a known time of occurrence, the time to repair only verified repairs. What is unknown is counted as unknown.

## Images with a vulnerability

Inspector finds a package, `image-impact` looks up the released workloads and writes REBUILD, NO_FIX_YET, UNUSED or
NOT_IN_INDEX. A person opens the change on GitHub, the pull request gates scan the new image, the release replaces the old one,
and the finding closes. AWS has no GitHub credential and starts no build.

## Grafana

People sign in with the operator user pool (invitation only, authenticator app). Three groups give the roles. The client is
public with PKCE, so no secret exists. Data sources: Prometheus or its managed store, and the warehouse with a read-only
database user. A plugin without a version, a digest and a signature is not part of the image.

## Patches and size

- Only standalone hosts with the tag `PatchGroup` are patched, one after the other; the first error ends the window. Packages
  come from the buckets in [patch-sources.json](../infra/catalog/patch-sources.json). Nodes and group members get a new image.
- Schedules change the minimum and maximum of the own fleet. They never set the number and never go below the floor.

## Stop conditions

Stop and report when a route has no row in the catalog, when a member alarm would send a message of its own, when an archive
record has no origin, when a query ends as FAILED twice, or when a rendered inventory shows a second collector.
