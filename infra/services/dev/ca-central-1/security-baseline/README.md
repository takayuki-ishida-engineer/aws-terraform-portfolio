# DEV security-baseline draft

This root composes `audit_logging`, `threat_detection`, `security_lake`, `private_ca`, `certificate_automation`. Its input and output contracts are in [main.tf.json](main.tf.json) and [operator-contract.tf.json](operator-contract.tf.json).

| Value | Effective configuration | Source |
|---|---|---|
| Region and scope | DEV, ca-central-1, synthetic committed account | Root override in `terraform.tfvars` |
| State | Local and per-root | Root fixed in `backend.tf` |
| Tool declarations | Terraform 1.17.0 and AWS Provider 6.72.0 | Root fixed in `versions.tf` |
| Resource configuration | Null | Root fixed for the draft in `features.auto.tfvars` and validation |
| Operator contract | Typed optional input; unresolved values require scoped evidence | Root input |

Terraform supplies the default project, environment and managed tags. Child modules supply resource-specific Name and service tags on supported resources.

The root remains an offline candidate. Provider lock adoption, real scope binding and any use requiring the operator workflow remain subject to Q3 and the original gates.

## Security Lake candidate (CF-37)

Both root and stack still reject every non-null configuration. The nullable
`configuration.security_lake` contract below describes child fixtures only.
All fields are optional. No sources or subscriber are selected by default.

| Field | Fixture contract |
|---|---|
| `mode`, `existing_ref` | Strings. Only `create` can declare resources. `existing` and `disabled` remain read-only with no sources or subscriber. |
| `key_arn`, `registration_role_arn`, `org_trail_arn`, `retention_days` | Create retains the exact synthetic CMK, registration role and Organization Trail strings, null existing reference and numeric 30-day retention. |
| `native_source_names` | Empty string set by default. Only CLOUD_TRAIL_MGMT, VPC_FLOW, ROUTE53 and SH_FINDINGS at source version 2.0. |
| `subscriber` | Null or one object. Required strings are `vendor` (elastic_security or splunk_enterprise_security), `subscriber_account_id` (explicit fixture 000000000000) and `external_id` (explicit fixture fixture-security-lake-subscriber). Required `source_names` is a nonempty string set contained in the enabled sources. |

PR-S retains ownership in this root and state. The dependency order is
authorized KMS, registration role and service prerequisites → data lake →
native sources → S3 subscriber → service-managed SQS notification. Each
source name has one writer for the scoped account and region only. CloudTrail
management events require an existing multi-region Organization Trail with
read and write management events. This module creates no organization,
trail or service role.

`candidate_resources.security_lake` exposes `data_lake_arn`,
`native_sources_candidate` and `subscriber_candidate`. The notification
resource supplies the scoped SQS ARN and URL. These outputs cannot establish
SIEM connectivity, ingestion or readiness. Never adopt an HTTPS subscriber
into this state. Datadog and Sumo HTTPS flows and vendor ingestion remain
unimplemented here.

Batch 09 resolves one SIEM through `technology_selection` without fanout.
Batch 10 binds verified interfaces through the existing Handoff. Keep direct
CloudWatch Logs and CloudTrail delivery disjoint from Security Lake coverage.
AWS native security remains independent. Real account scope, source availability,
service permissions, SQS access, vendor reader and normalization remain open.

O-02／O-13-B06B-01 covers only the four protected CF-37 files and expires on
successful push or starting baseline mismatch. It grants no permanent writer
change, organization management, activation, migration, deletion or execution.
