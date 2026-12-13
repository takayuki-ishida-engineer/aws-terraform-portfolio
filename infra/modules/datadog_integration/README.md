# datadog_integration (pre-implementation, pass 11)

This module holds Datadog's side of `apm = datadog` and `siem = datadog_cloud_siem`. The
agent is in `kubernetes/gitops/alternatives/apm/datadog-agent.template.yaml`. Log
transport goes through `infra/modules/log_stream_forwarder` (Firehose, destination
Datadog).

| Resource | Purpose |
| --- | --- |
| `module.role` (`saas_integration_role`) | `<project>-<env>-role-datadog`: role delegation with the Datadog-issued external ID |
| `data.datadog_integration_aws_iam_permissions_standard` | The provider's own minimum action list for the role. No list is invented |
| `datadog_integration_aws_external_id` | External ID issued by Datadog. It must be used within 48 hours of creation (provider documentation) |
| `datadog_integration_aws_account` | Account, regions, metric namespaces, X-Ray traces and optional CSPM |
| `datadog_logs_index` | `<project>-<env>-main`: Standard-tier retention, a daily cap with a warning, and debug sampling |
| `datadog_monitor` × 4 | Error ratio and p95 latency of the APM service, a failed dbt Job, and container restarts |
| `datadog_security_monitoring_rule` (optional) | CloudTrail detections: root activity, trail tampering, KMS key deletion |

## Effective configuration

| Setting | Value | Source | Reason |
| --- | --- | --- | --- |
| Metric namespaces | ALB, NLB, API Gateway, RDS, DynamoDB, Lambda, Kafka, Firehose, Redshift Serverless, NAT Gateway, EKS | Module Default | Only services the portfolio runs, which bounds the GetMetricData cost |
| Custom metrics | off | Module Fixed | Application metrics come from the agent or OTLP |
| CSPM | off | Module Default | Needs the SecurityAudit policy and is billed separately |
| Log retention | 15 days | Module Default | A two-week look-back. The allowed values depend on the Datadog contract |
| Daily cap | 10,000,000 events, warning at 80 % | Module Default | Cost guard |
| Debug sampling | 90 % excluded | Module Default | Volume control. Errors and warnings are kept |
| Error ratio warning / critical | 2 % / 5 % over 10 min | Module Default | Portfolio SLO candidate |
| p95 latency warning / critical | 0.5 s / 1 s over 10 min | Module Default | Portfolio SLO candidate |
| Monitor re-notify | 60 min | Module Fixed | Avoids alert fatigue |
| SIEM evaluation / keep-alive / max signal | 5 min / 1 h / 24 h | Module Fixed | Bounded signal lifetime for a log detection |

External inputs:
- the Datadog principal for the organization's site;
- API and application keys, set in the operator environment (`DD_API_KEY`, `DD_APP_KEY`)
  or through keyless AWS authentication of the provider;
- `@handles` for notifications.

Open verifications (NOT_VERIFIED):
- the root span name of the built image (`servlet.request` is the Java tracer default);
- the CloudTrail attribute paths in the SIEM queries against the actual log pipeline.
