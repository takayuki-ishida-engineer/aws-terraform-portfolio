# DEV external-services root (pre-implementation asset, pass 11)

Each candidate vendor block connects to its own module. Scoped selection constrains each non-null request. Every vendor block is `null` in the committed
`terraform.tfvars` and refused by an M2a validation, so this root creates nothing until a
separate Owner authorization. Local backend (DEV rule). Not run: no plan, no test and no
provider was contacted in pass 11.

## Selected infrastructure

| Block | Module | Vendor objects | AWS objects |
| --- | --- | --- | --- |
| `datadog` | `datadog_integration` | AWS integration for APM, CSPM or Lake, 4 monitors for APM, independent general logs index and 3 optional Cloud SIEM rules | `<project>-dev-role-datadog` with read and deny policies for APM, CSPM or Lake |
| `newrelic` | `newrelic_integration` | Metric Streams PUSH, VPC-only PULL, alert policy, 4 NRQL conditions | `<project>-dev-role-newrelic` |
| `splunk_observability` | `splunk_observability_integration` | AWS integration, 4 detectors | `<project>-dev-role-splunkobs` |
| `dynatrace` | `dynatrace_integration` | AWS credentials, management zone, alerting profile | `<project>-dev-role-dynatrace` |
| `sumologic` | `sumologic_config` or legacy `sumologic_integration` | Native collector and 365-day partition, CSE mapping pending | No native polling role |
| `splunk_platform` | `splunk_platform_config` | indexes (logs 90 d, security 365 d), search-only analyst role without inherited roles, optional saved searches. Other role assignments can broaden access. Native ES correlation searches remain unimplemented | none |
| `elastic` | `elastic_stack_config` | Independent log, security and vector search contracts | none |
| `pagerduty` | `pagerduty_service` | escalation policy, service | none |
| `grafana` | `grafana_alerting` | data source, folder, Application SLO Dashboard, rule group, SNS blocked | none |
| `solarwinds` | `solarwinds_observability_config` | `alerts` (Root Override, default `{}`), with metric names from the external tenant metric catalog | none |

SonarQube (Web API, `cicd/sonarqube/configure_project.py`), Vault
(`vault-config` root) and Artifactory (`artifactory` root) are configured elsewhere.
The AppDynamics Controller configuration lives in `cicd/appdynamics/` and its
telemetry templates live in Kubernetes GitOps. The observability event adapter
handles BMC Helix and PagerDuty event delivery. All three paths are NOT_ACTIVATED.

## Effective values

| Value | Source | Effective value |
| --- | --- | --- |
| `environment`, `region` | Root Override (locals) | `dev`, `ca-central-1` |
| vendor blocks | Root Override (`terraform.tfvars`) | `null` (M2a) |
| `aws_account_id` | Root Override (`terraform.tfvars`) | DUMMY `000000000000`, the sole allowed AWS account. Replace only in untracked `local.auto.tfvars` under separate authorization |
| `endpoints.datadog_api_url` | Root default | `null`. Datadog requires an explicit HTTPS URL |
| `endpoints.newrelic_region` | Root default | `null`. New Relic requires explicit `US` or `EU` |
| `endpoints.splunk_management` | Root default | `null`. HTTPS required when supplied |
| other endpoints | Root Override (local values) | none committed. URL inputs require HTTPS |
| `splunk` `insecure_skip_verify` | Module Fixed in this root | `false` (the provider default is `true`) |
| `elasticstack` `insecure` | Module Fixed in this root | `false` |
| thresholds, retention, intervals | Module Default | see each module README |

The account restriction applies to the AWS provider only. Provider initialization
and configuration for unselected vendors are NOT_VERIFIED. Providers may apply
internal defaults to unset inputs. M2a remains in force.

| Candidate | Explicit non-secret input required when non-null (after separate authorization) |
|---|---|
| Datadog | `endpoints.datadog_api_url` even for SIEM-only. APM requires `service_name`. APM, CSPM or Lake requires documented `datadog_principal_arns` |
| New Relic | `endpoints.newrelic_region` (`US` / `EU`) |
| Splunk Observability | `endpoints.signalfx_api_url` |
| Dynatrace | `endpoints.dynatrace_env_url` |
| Sumo Logic | `endpoints.sumologic_deployment` (existing module enum) |
| Splunk Platform | `endpoints.splunk_management` |
| Elastic | `endpoints.elasticsearch_url`; `endpoints.kibana_url` when `security_detections = true`; approved CA file where required for trust |
| Grafana | `endpoints.grafana_url` |
| SolarWinds | `endpoints.solarwinds_base_url` (documented SaaS datacenter tfproxy URL) |

All candidates remain null and activation-blocked. These input requirements do not imply provider configuration or runtime verification. Credentials remain outside Terraform inputs and state.

## Secrets

Credentials come only from the operator environment: `DD_API_KEY` / `DD_APP_KEY`,
`NEW_RELIC_API_KEY`, `SFX_AUTH_TOKEN`, `DYNATRACE_API_TOKEN`, `SUMOLOGIC_ACCESSID` /
`SUMOLOGIC_ACCESSKEY`, `SPLUNK_AUTH_TOKEN`, `ELASTICSEARCH_API_KEY`, `PAGERDUTY_TOKEN`,
`GRAFANA_AUTH`, and `SWO_API_TOKEN` (SolarWinds Full Access token). Objects whose creation returns a secret into State are
not managed: the PagerDuty Events API integration key, Splunk HEC tokens, Sumo Logic
HTTP source URLs, Grafana service account tokens, SolarWinds API tokens, Datadog API /
application keys and the New Relic license key. Operators create them in the vendor
console and register them in Secrets Manager (approach A).

## Blockers

**Sumo Logic activation is blocked.** M2a retains `sumologic = null`.
Both paths require explicit deployment. Only the blocked polling branch uses vendor principals. Terraform does not provision the polling source.
`sumologic_cloudtrail_source_candidate` returns an empty map under M2a
and otherwise supplies non-secret input only. Readiness, previous state
custody and external ownership require separate approval.

 Keeping secrets out of state is a
requirement. The v3.5.1 polling source provider writes its computed SNS
notification URL to state. Role-based authentication does not establish
whether the URL contains credentials. Omitting or masking outputs cannot
prevent this storage. Never log or output the URL. Do not create, refresh,
import or apply the source until credential semantics and a compliant
provisioning strategy are resolved.

Vendor contracts and tenants, the per-site Datadog and Dynatrace AWS principals, the
New Relic and Sumo Logic account IDs, PagerDuty schedule IDs, and the provider lock
file (protected-file candidate). Metric names, attribute paths and query syntax in the
modules are NOT_VERIFIED against a live tenant.

## Root inputs

[local.auto.tfvars.example](local.auto.tfvars.example) is a template that
Terraform does not load automatically. Only after separate Owner approval,
supply non-secret replacements in this directory's untracked `local.auto.tfvars`.
Never commit real environment values or secrets.

| Input | Effective value or default | Source | Replacement or constraint |
| --- | --- | --- | --- |
| `project` | `project` | Root Override | DUMMY / EXTERNAL INPUT. Approved project name |
| `aws_account_id` | `000000000000` | Root Override | DUMMY / EXTERNAL INPUT. Sole allowed AWS account |
| `endpoints` | `{}` | Root default | Optional fields below accept non-secret external inputs |
| `endpoints.datadog_api_url` | `null` | Root default | Explicit HTTPS URL required for Datadog |
| `endpoints.newrelic_region` | `null` | Root default | Explicit `US` or `EU` required for New Relic |
| `endpoints.signalfx_api_url` | `null` | Root default | HTTPS API URL |
| `endpoints.dynatrace_env_url` | `null` | Root default | HTTPS environment URL |
| `endpoints.sumologic_deployment` | `null` | Root default | Tenant deployment identifier |
| `endpoints.splunk_management` | `null` | Root default | HTTPS management URL |
| `endpoints.elasticsearch_url` | `null` | Root default | HTTPS Elasticsearch URL |
| `endpoints.elastic_ca_file` | `null` | Root default | Local CA file path |
| `endpoints.kibana_url` | `null` | Root default | HTTPS Kibana URL |
| `endpoints.grafana_url` | `null` | Root default | HTTPS Grafana URL |
| `endpoints.solarwinds_base_url` | `null` | Root default | Required for SolarWinds. Choose the documented `na-01`, `na-02` or `eu-01` HTTPS endpoint at `/v1/tfproxy` |

M2a requires all ten vendor blocks to remain `null`. Required fields below
apply only inside a future authorized block. Optional field values shown
are Root defaults. Tenant identifiers and catalog entries are EXTERNAL INPUT.

| Input | Effective value or default | Source | Replacement or constraint |
| --- | --- | --- | --- |
| `datadog` | `null` | Root Override | At least one capability required. Defaults are `apm_enabled = true`, `logs_index_enabled = true`, `cspm = false`, `cloud_siem = false`. Optional `notify = []`. Supply `service_name` for APM and site principals (`datadog_principal_arns`, default `[]`) for APM, CSPM or Lake |
| `newrelic` | `null` | Root Override | Requires `account_id`, `app_name`, tenant-reviewed `principal_arns`, `metric_stream` and explicit `endpoints.newrelic_region` (`US` or `EU`). Optional `runbook_url = null` |
| `splunk_observability` | `null` | Root Override | Requires `service_name`. Optional `notifications = []` |
| `dynatrace` | `null` | Root Override | Requires `dynatrace_principal_arns`. No optional fields |
| `sumologic` | `null` | Root Override | Native requires deployment and hex account ID, empty principals and absent CloudTrail. Complementary polling is blocked. |
| `splunk_platform` | `null` | Root Override | All optional. `security_detections = false`, `alert_emails = []` |
| `elastic` | `null` | Root Override | Defaults to `logs_enabled = true`, `security_detections = false`, `security_retention_days = 365`, `ai_search = null` and both external sets empty |
| `elastic.ilm_attachment_template_names` | Empty set | Root default | Only approved existing external log templates dedicated to this project and environment. Confirm ownership, `@custom` reference and lifecycle compatibility before setting names. The output lists configured names only and cannot establish effective retention. See the [module README](../../../../modules/elastic_stack_config/README.md) |
| `pagerduty` | `null` | Root Override | Requires an `escalation` list with `delay_minutes` and `targets` per step. Each target requires `type` and `id`. Optional `team_id = null` |
| `grafana` | `null` | Root Override | M2a null only. Future Grafana contract below |
| `solarwinds` | `null` | Root Override | Both fields optional. `notification_configuration_ids = []`, `alerts = {}` |
| `solarwinds.alerts[name]` | `trigger_delay_s = 300` | Root default | Each entry requires `severity`, `metric_name`, `target_entity_types`, `aggregation_type`, `threshold` and `duration`. Delay is optional |

See each listed vendor module's README under `infra/modules/` for module
settings. Provider internal defaults, configuration of unselected providers,
tenant metrics and schema compatibility remain NOT_VERIFIED.

## SolarWinds provider

The root sets `base_url` from the explicit endpoint and fixes `debug_mode = false`.
The documented `SWO_BASE_URL` fallback cannot satisfy the candidate input
requirement. Fallback and unselected provider behavior remain NOT_VERIFIED.
The [v0.2.18 provider documentation](https://github.com/solarwinds/terraform-provider-swo/blob/v0.2.18/docs/index.md)
is the design reference. The installed schema remains unverified.

The AWS integration role and tenant onboarding are unimplemented. They require
the tenant wizard's official IAM policy, approved scope and continuous AWS
Config recording owned by `security-baseline`.

The Datadog defaults preserve compatibility. Selection is checked offline. Trusted handoff remains pending. M2a keeps the candidate null. SIEM-only candidates still
need the site URL and separate log ingestion and security product setup.
Candidate outputs allow null role and index values and empty monitor and
SIEM rule maps. Grafana exposes `application_slo_dashboard_uid` alongside
the data source and folder UIDs.


## Elastic capability contracts

Elastic defaults to logs only. For SIEM alone set `logs_enabled` = false and
`security_detections` = true with the required Lake binding. For AI alone set `logs_enabled` = false and supply
`ai_search` with approved `embedding_model` and `embedding_dimensions`. Combine
any enabled capabilities on the same environment cluster. Keep elastic null
under M2a. No selection here establishes runtime readiness.

With both name sets empty, logs use `logs-<project>-dev-application`. External
mode requires both `ilm_attachment_template_names` and `external_log_data_stream_names`
with exact dedicated names. Confirm template ownership, @custom, precedence,
lifecycle and stream matches. No adoption. Security uses the dedicated Fleet stream below
and AI uses `ai-<project>-dev-documents`. Confirm producer mappings, KQL against
converted events, model compatibility, identity grants and entitlements first.

The elastic entry of `external_services_candidate` reports configured values only.
Log outputs are `ilm_policy`, `analyst_role`, `ilm_attachment_template_names` and
`log_data_stream_names`. Security adds `security_data_stream_name`, `security_ilm_policy_name`,
`security_analyst_role` and `security_rule_ids`. AI adds `ai_index_name`, `ai_reader_role`,
`ai_writer_role`, `ai_embedding_model` and `ai_embedding_dimensions`. Disabled capabilities
return null scalars and empty collections.

## New Relic trust

Review each required account root or role ARN against current vendor documentation
for the tenant. There is no default principal. Confirm provider account identity
against the selected account ID before activation. M2a requires newrelic to remain null.
The root supplies aws_account_id and ca-central-1 separately from the
New Relic account and US/EU tenant region. VPC inventory runs at 900 s
with NAT and VPN disabled in the candidate. B09 owns selection and B10
binds approved storage, key and secret references through common Handoff
with the policy owners. No separate writer or activation is authorized.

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

## Security Lake ingestion candidates

The AWS root requires elastic.security_lake exactly with security_detections.
Supply subscriber_id, subscriber_arn, role_arn, external_id, sqs_arn, sqs_url,
source_names including CLOUD_TRAIL_MGMT, fleet_server_host_id and data_output_id.
Fleet owns logs-amazon_security_lake.event-<namespace> where namespace replaces
hyphens in <project>-dev with underscores. B07 requires compatible self-managed
ECK, Fleet Server, enrolled Agent, short-lived reader identity and private TLS.
Require exclusive environment cluster and template @custom lifecycle ownership.
Verify version 2.0 OCSF 1.1.0 to ECS mapping, including positive and negative
region/account cases and unmapped.recipientAccountId when cloud.account.id is
absent. Never substitute actor identity or drop the account filter.

Datadog requires datadog.security_lake exactly with cloud_siem. Supply bucket_arn,
source_names, region ca-central-1 and kms_key_arn. SIEM-only disables apm_enabled,
cspm and logs_index_enabled but requires approved principal ARNs and site URL.
Confirm the single tenant/account writer, Log Management and Cloud SIEM rights,
non-rollup object layout and bucket/key policies granting the role access.
No policy edits or HTTPS provisioning here. Existing raw rules cannot cover
Lake events. Native mapping and separate HTTPS writer approval remain pending.

Both vendor entries expose nullable security_lake_ingestion_candidate metadata
(Fleet policy and subscriber bindings or Datadog role and source scope).
Datadog also exposes aws_external_id when linked. Keep both candidates null
under M2a. B09/B10 bind one SIEM and verified Handoff, without fanout or
fallback. Require approved separation across shared accounts and regions.
No overlapping CloudTrail or CloudWatch Logs delivery. Deduplicate notifications
and records separately. AWS native security and retention remain independent.

## Grafana candidate

Keep `grafana = null`. Future nested fields only:

```hcl
selection_reference = object({ interface_version = number, environment = string, or = map(string), and = map(bool), optional = map(bool), sha256 = string })
target = object({ url = string, workspace_id = optional(string), workspace_arn = optional(string), role_arn = optional(string) })
metrics_source = object({ kind = string, url = string, region = optional(string), workspace_arn = optional(string) })
sns_topic_arn = optional(string)
```

B09 derives both selections and requires Prometheus collection and an explicit
ADOT boolean. The V1 document hash checks integrity only. B10 must independently
verify the same V2 scope, generation, digest, producer outputs and private
connectivity, including the actual account and selected metrics endpoint.

Match `target.url` exactly to `endpoints.grafana_url`. Managed Grafana
requires the scoped workspace ID, ARN, workspace role ARN and HTTPS workspace
base URL. Self-managed Grafana requires an approved private HTTPS base URL
without managed identifiers. DNS syntax cannot prove privacy. No redirects.
For AMP use kind `amp`, exact workspace ARN, region and query URL. Only
self-managed Grafana can use `in_cluster` with the reviewed same-cluster
Service URL and port, omitting region and ARN. Keep SNS null.

Require reachable authenticated endpoints and independently reviewed operator
token custody and rotation before configuration. Provider authentication
through external `GRAFANA_AUTH`, plugin compatibility and selected endpoints
remain unverified. The existing Grafana modules retain sole ownership.

## Bound vendor inputs (09A)

The scoped AWS reference carries the five scope fields and the unchanged v1 document. The resource-free binding passes all 11 OR, six AND and three OPTIONAL inputs explicitly back to the original resolver and compares the complete result. Terraform object conversion can discard extra fields and coerce scalars. B10 must validate raw JSON, duplicate and unknown fields, canonical envelope digest, independently expected source and lineage. The Terraform checksum detects compatibility errors. It provides no signature or receipt. Do not compare it with Python canonical bytes.

The [function keys](../../../../modules/technology_selection/README.md) constrain presence and compatibility. All null inputs still work without a reference. Selection alone creates no instance. Provider initialization, credentials, O-23 effective firewall and explicit egress allowlists remain independent requirements. No NAT fallback. B10 must authenticate route evidence and B11 must verify native capabilities.

| Scenario | Required behavior |
|---|---|
| Datadog APM / SIEM / both | Exact APM and SIEM flags. Lake only with SIEM. SIEM alone requires APM and logs index false. Support indexing requires APM and scoped reviewed groups. CSPM stays blocked. |
| Elastic logs / security / AI | Each single function, any pair or all three must match exactly. Log ILM inputs stay with logs. Security uses the dedicated Fleet template. AI uses its own model and dimensions. |
| Splunk logs / ES / both / neither | Only logs / only security / both indexes / absent request. Raw searches disabled. ES content, CIM and token binding pending. |
| Native Sumo | Collector and partition only. No polling role, CSE rule or source registration. |
| Complementary CloudTrail | Reject until independent disjoint-source evidence. Never switch populated collector addresses without a lifecycle decision. |
| New Relic | Existing metric stream only. No second generic forwarder. |
| Grafana | Self-managed supports local Prometheus or AMP. Managed requires AMP. Current AMP binding requires Prometheus collector. Nested v1 must match. |
| AppDynamics / SolarWinds | AppDynamics does not select Splunk Observability. SolarWinds needs independent hybrid scope. |

Keep TLS and operator credential custody unchanged. Empty module maps provide no authentication or reachability evidence.
