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
| `event_integration_adapter` (pass 7) | `event_integration_adapter` (OPTIONAL `bmc_helix`, vendor-neutral) | Null; when set, keyed by purpose: SNS → SQS (redrive 5, DLQ 14 days) → VPC Lambda → HTTPS endpoint in `allowed_hosts`, DynamoDB dedupe TTL 3600 s, timeout 5 s; log retention 30 / 90 / 365 days DEV / STG / PROD | Root Override (retention), Module Defaults; endpoint, auth and mapping are external inputs |

Output `log_analytics_collection` is an empty map. The A4 data-search domain stays in
the data-warehouse root and is unchanged.
