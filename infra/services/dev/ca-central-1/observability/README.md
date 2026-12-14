# DEV observability draft

This root composes `amp_workspace`, `observability_alarms`, `log_detection`, `synthetics_canary`. Its input and output contracts are in [main.tf.json](main.tf.json) and [operator-contract.tf.json](operator-contract.tf.json).

| Value | Effective configuration | Source |
|---|---|---|
| Region and scope | DEV, ca-central-1, synthetic committed account | Root override in `terraform.tfvars` |
| State | Local and per-root | Root fixed in `backend.tf` |
| Tool declarations | Terraform 1.17.0 and AWS Provider 6.72.0 | Root fixed in `versions.tf` |
| Resource configuration | Null | Root fixed for the draft in `features.auto.tfvars` and validation |
| Operator contract | Typed optional input; unresolved values require scoped evidence | Root input |

Terraform supplies the default project, environment and managed tags. Child modules supply resource-specific Name and service tags on supported resources.

The root remains an offline candidate. Provider lock adoption, real scope binding and any use requiring the operator workflow remain subject to Q3 and the original gates.

## Pre-implementation drafts (local branch)

`preimpl-observability.tf` and `preimpl-log-analytics.tf` add M2a Closed Draft inputs
beside the main-owned contract. They default to `null` and validation refuses any
other value, so nothing is created and the activation state is unchanged.

| Input | Module | Effective value | Source |
|---|---|---|---|
| `log_analytics_collection` | `opensearch_serverless_collection` (purpose `logs`, TIMESERIES) | Null; when set: private VPC endpoint, no public access, retention 30 days, writers are the Firehose roles of `opensearchserverless` forwarders | Root fixed for the draft; Module Defaults |
| `cloudwatch_observability_addon`, `amp_ingest_identity`, `managed_grafana` | modules of the same names | Null (earlier passes) | Root fixed for the draft |
| `log_stream_forwarder` | `log_stream_forwarder` | Null; destination `splunk`, `http_endpoint` or `opensearchserverless` (endpoint and ARN from the collection) | Root fixed for the draft |
| `event_integration_adapter` (pass 7) | `event_integration_adapter` (`generic` default, `bmc_helix_v2` or `pagerduty_v2`) | M2a requires null. No automatic selection. Candidate path by purpose: SNS → SQS (redrive 5, DLQ 14 days) → VPC Lambda → HTTPS endpoint in `allowed_hosts`, DynamoDB dedupe TTL 3600 s, timeout 5 s; log retention 30 / 90 / 365 days DEV / STG / PROD | Root Override (retention), Module Defaults; external inputs include endpoint, vendor secret ARN, network, versioned Lambda artifact and generic auth/mapping settings |

Output `log_analytics_collection` is an empty map. The A4 data-search domain stays in
the data-warehouse root and is unchanged.

## Scoped selection (09A)

The scoped AWS reference carries the five scope fields and the unchanged v1 document. The resource-free binding passes all 11 OR, six AND and three OPTIONAL inputs explicitly back to the original resolver and compares the complete result. Terraform object conversion can discard extra fields and coerce scalars. B10 must validate raw JSON, duplicate and unknown fields, canonical envelope digest, independently expected source and lineage. The Terraform checksum detects compatibility errors. It provides no signature or receipt. Do not compare it with Python canonical bytes.

See the [function projection](../../../../modules/technology_selection/README.md). The candidate reports missing selection, missing inputs, offline matches and unresolved context separately. Independent alarms, canaries and log detection remain available without selection. All M2a null gates remain closed.

| Scenario | Candidate behavior |
|---|---|
| CloudWatch baseline with external APM | Keep Container Insights and Fluent Bit. Application Signals follows only CloudWatch APM. |
| AMP | Require its workspace and Prometheus collector for the current ingestion path. Self-managed Grafana uses the query identity. Managed Grafana excludes that identity and requires AMP plus the collector. |
| Logs | AOSS needs the TIMESERIES collection. Splunk needs dedicated HEC evidence. Elastic uses its agent path. Unselected logs grant no route. |
| SIEM, AI and New Relic metrics | No generic Firehose substitute, duplicate metric stream or A4 fallback. Native subscriber and vendor owners remain separate. |
| Events | Only pagerduty with pagerduty_v2 or helix with bmc_helix_v2. Reject unknown purposes, generic mode and overlapping topics. |
| Missing route ownership | B10 must exclude duplicate Alertmanager and SNS paths. B11 verifies credentials and O-23 firewall evidence before external delivery. |

B12 assertions must distinguish generic child capabilities from the narrower root contract. No delivery or provider readback is implied.

## Scoped selection candidate (B09B)

legacy_observability_assertions compares a supplied aws_native or datadog profile and AMP boolean with the scoped projection. Unsupported APM profiles remain contextual blockers without conversion. Native CloudWatch stays independent. Profile catalogs and features.auto.tfvars do not select technology. Database engine assertions, independent A4, network, security, KMS and backup contexts retain separate ownership. B10 owns the actual legacy consumer binding.

The optional technology_selection_reference is compared with independently configured scope. A null reference preserves independent baseline inputs. effective_selection_candidate remains BLOCKED with activation_permitted=false. BOUND_OFFLINE describes input consistency only. V1 digest metadata cannot establish provenance. B10 trusted selection and Q3 activation remain pending.
