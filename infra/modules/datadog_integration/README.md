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
| `datadog_integration_aws_account` | Account and regions for APM, CSPM or Lake. Metrics follow APM. The X-Ray service block is empty |
| `datadog_logs_index` | `<project>-<env>-main`: Standard-tier retention, a daily cap with a warning, and debug sampling |
| `datadog_monitor` × 4 | Error ratio and p95 latency of the APM service, a failed dbt Job, and container restarts |
| `datadog_security_monitoring_rule` (optional) | CloudTrail detections: root activity, trail tampering, KMS key deletion |

## Capability combinations

| Scenario | apm_enabled | logs_index_enabled | cspm | cloud_siem | AWS role/account | Logs index | APM monitors | SIEM rules |
|---|---:|---:|---:|---:|---|---|---|---|
| Existing default | true | true | false | false | 1 | 1 | 4 | 0 |
| APM without general index | true | false | false | false | 1 | 0 | 4 | 0 |
| Lake SIEM-only | false | false | false | true | 1 | 0 | 0 | 3 |
| APM + SIEM | true | true | false | true | 1 | 1 | 4 | 3 |
| CSPM-only | false | false | true | false | 1 | 0 | 0 | 0 |
| Logs-only | false | true | false | false | 0 | 1 | 0 | 0 |
| All disabled | false | false | false | false | refused | — | — | — |

Counts apply to a requested module instance. The DEV root keeps the candidate
null under M2a. The defaults for `apm_enabled` and `logs_index_enabled` are
true for compatibility. Both `cspm` and `cloud_siem` default to false.
Technology Selection does not yet supply these flags.

APM requires `service`. A supplied service must have a lowercase name and
warning thresholds below critical thresholds. APM or CSPM requires documented
site principals in `aws.datadog_principal_arns` and creates the AWS integration,
external ID and role using the standard IAM permission data source. CSPM adds
SecurityAudit. CSPM alone leaves metrics, automute and alarm collection off.
Account ID and regions remain required, including for SIEM query scope.

Cloud SIEM rules detect events in ingested logs independently of the general
logs index. Ingestion, dedicated security index, Security Filter and tenant
product contract remain unresolved. The empty Lambda forwarder block does
not configure ingestion.

Without the respective capabilities, `role_arn` and `logs_index_name` are
null and `monitor_ids` and `siem_rule_ids` are empty maps. Counted instances
now use index `[0]`. Review ownership and existing state before activation.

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
- the Datadog principals for the organization's site when using APM, CSPM or Lake;
- API and application keys, set in the operator environment (`DD_API_KEY`, `DD_APP_KEY`)
  or through keyless AWS authentication of the provider;
- `@handles` for notifications.

Open verifications (NOT_VERIFIED):
- the root span name of the built image (`servlet.request` is the Java tracer default);
- the CloudTrail attribute paths in the SIEM queries against the actual log pipeline.

## AWS wrapper and delegated configuration

The wrapper keeps the standard IAM permissions lookup, role, external ID,
AWS account, CSPM and account-scoped CloudTrail definitions. It supplies
typed rules to the child, which owns the general logs index, monitors
and detection resources. Empty `security_rules` creates no rules. CSPM alone
legitimately leaves the child empty. The wrapper still requires `aws` even
for SIEM-only use. Site authentication and metrics remain NOT_VERIFIED.
Field mapping, OCSF, ingestion and deduplication remain open for Batch 06.

Existing defaults remain unchanged. A single
[`datadog_config`](../datadog_config/README.md) instance inherits the root's
default vendor provider. The wrapper passes through `logs_index_name`, `monitor_ids`, `siem_rule_ids`.
AWS resource addresses and the root's M2a gate stay unchanged.

| Previous address | Address under `module.config` |
| --- | --- |
| `datadog_logs_index.this` | `module.config.datadog_logs_index.this` |
| `datadog_monitor.error_ratio` | `module.config.datadog_monitor.error_ratio` |
| `datadog_monitor.p95_latency` | `module.config.datadog_monitor.p95_latency` |
| `datadog_monitor.dbt_job_failed` | `module.config.datadog_monitor.dbt_job_failed` |
| `datadog_monitor.crash_loop` | `module.config.datadog_monitor.crash_loop` |
| `datadog_security_monitoring_rule.this` | `module.config.datadog_security_monitoring_rule.this` |

The `moved` blocks describe all instance keys within the same root and state.
No state operation has run here. Compatibility and replacement behavior
remain NOT_VERIFIED. Batch 12 must retain AWS and output assertions in
wrapper tests and move vendor resource assertions into child tests.
Catalog, impact mapping and lock alignment remain pending separate approval.

## Security Lake

security_lake defaults null for legacy direct callers. Lake SIEM requires
reviewed site principals and one integration per account/tenant even with
metrics, CSPM and general indexing off. No concurrent environment writers.
Standard permissions apply only to APM/CSPM and need B11 deny review.
SIEM alone uses GetBucketLocation plus scoped s3_read with KMS via S3.
Verify bucket_arn ownership, kms_key_arn policies and exact non-rollup
aws/SOURCE/2.0/region=REGION/accountId=ACCOUNT/* for each selected source.
Block mismatches without widening permissions. Bucket and key policies stay
with their owners. aws_external_id and security_lake_ingestion_candidate
are trust and scope metadata only.

The three rules are LEGACY_RAW_CANDIDATE. Block activation pending native
source:amazon-security-lake mapping, grouping and deduplication. No overlapping
raw trail delivery. Require Log Management and Cloud SIEM entitlements,
separate HTTPS writer approval and ingestion, storage and KMS cost review.
