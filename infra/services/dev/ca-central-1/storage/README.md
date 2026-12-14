# DEV storage root (pre-implementation, pass 9)

Owns the customer-managed S3 bucket inventory from design page 1 through
[`s3_purpose_buckets`](../../../../modules/s3_purpose_buckets/README.md).
`s3_inventory = null` (committed) creates nothing. It has not been planned, applied or
verified against AWS. Local State, as for every DEV root.

## Selected infrastructure

| Purpose | Bucket | Encryption | Notes |
| --- | --- | --- | --- |
| `access-logs` | `<project>-dev-s3-access-logs` | SSE-S3 (Module Fixed rule for log targets) | Server access logs of every other purpose bucket |
| `audit` | `<project>-dev-s3-audit` | SSE-KMS, `logs` key | Empty source lists grant nothing. CloudTrail requires exact trail ARNs and Config requires its regional account service context. Both require SourceAccount. |
| `app-data` | `<project>-dev-s3-app-data` | SSE-KMS, `data` key | Application objects; access through the S3 gateway endpoint and IAM |
| `mtls-truststore` | `<project>-dev-s3-mtls-truststore` | SSE-KMS, `security` key | Versioned truststore object for REST API mutual TLS |
| `data-raw` | `<project>-dev-s3-data-raw` | SSE-KMS, `data` key | Firehose / MSK Connect landing zone; EventBridge notifications on |
| `data-processed` | `<project>-dev-s3-data-processed` | SSE-KMS, `data` key | EMR Serverless / Glue output; warehouse source |
| `data-artifacts` | `<project>-dev-s3-data-artifacts` | SSE-KMS, `data` key | Flink JARs and Spark entry points |
| `delivery-failures` (optional) | `<project>-dev-s3-delivery-failures` | SSE-KMS, `logs` key | Selected Firehose failures only |

Not here: Terraform State (`tfstate` root), Lambda artifacts (`serverless-api`), the MWAA
DAG bucket (external owner) and the Security Lake bucket (service-created).

## Effective values (environment matrix)

| Value | DEV | STG | PROD | Source |
| --- | --- | --- | --- | --- |
| Audit expiry | 90 days | 400 days | 2557 days | Root Override |
| Audit Object Lock | off | GOVERNANCE 30 days | GOVERNANCE 365 days | Root Override |
| Audit IA / Glacier IR | none | 30 / 90 days | 30 / 90 days | Root Override |
| Raw data expiry | 30 days | 90 days | 400 days | Root Override |
| Noncurrent expiry (data, audit) | 7 days | 30 days | 90 days | Root Override |
| Truststore and artifact noncurrent expiry | 90 days | 90 days | 90 days | Root Override |
| Ownership, public access, TLS, foreign-key deny | as module | as module | as module | Module Fixed |

The STG and PROD columns are applied by the environment materializer, which rewrites
`environment = "dev"`. These retention values are portfolio defaults, not contractual
requirements. COMPLIANCE mode needs an Owner decision because it cannot be shortened.

## Consumer bindings

The `s3_inventory.inventory.consumer_bindings` output lists the hand-off value for each
consumer:
- the audit bucket for `security-baseline` (CloudTrail, Config);
- the truststore URI for `api`;
- the raw bucket for Firehose;
- the artifact bucket for Flink and EMR;
- the processed bucket for EMR output;
- Glue Catalog locations;
- standard backup ARNs for `app-data` and `data-raw`, derived from the existing tags. `data-processed` is excluded. No tag or backup selection changes.

No consumer reads this root's State. Do not copy these values to live overrides without approved trusted producer binding and separate activation approval.

## Root inputs

[local.auto.tfvars.example](local.auto.tfvars.example) is a template. Terraform
does not load it automatically. Only after separate Owner authorization,
place approved non-secret overrides in this directory's untracked
`local.auto.tfvars`. Never commit real environment values or secrets.

| Input | Effective value or default | Source | Replacement or constraint |
| --- | --- | --- | --- |
| `project` | `project` | Root Override | DUMMY / EXTERNAL INPUT. Replace with the approved project name |
| `aws_account_id` | `123456789012` | Root Override | DUMMY / EXTERNAL INPUT. Use the approved DEV account |
| `s3_inventory` | `null` | Root Override | Keep disabled pending separate approval |
| `s3_inventory.key_ref.keys` | Required for inventory | External input | Six distinct same-account regional CMK UUID ARNs and exact aliases |
| `s3_inventory.failure_delivery` | null | Root default | Explicit purposes and approved retention only |
| `s3_inventory.trail_arns` | `[]` | Root default | Optional CloudTrail source ARN list |
| `s3_inventory.config_source_arns` | `[]` | Root default | Optional AWS Config source ARN list |
| `s3_inventory.access` | `{}` | Root default | Optional map keyed by bucket purpose |
| `access[purpose].readers` | Empty set | Root default | Optional same-account reader role ARNs |
| `access[purpose].writers` | Empty set | Root default | Optional same-account writer role ARNs |

The key and consumer handoffs remain incomplete. The example shows a future
manual input format only. Keeping `s3_inventory` null is an operational rule.
Terraform validation does not enforce a null-only value (F-GATE-01 remains open).

## Delivery and storage candidate (08B-1)

Keep `s3_inventory = null` operationally mandatory while the M2a gate
(O-06 / F-GATE-01) remains open. The example's empty lists remain valid
and grant neither audit service access. Nonempty `access["audit"].writers`
is rejected. CloudTrail requires exact same-scope trail ARNs. Config uses
`arn:aws:config:ca-central-1:<account>:*` with the same account condition.
Delivery requires the bucket-owner-full-control header. Audit prefixes,
actual service context and recorder-role access remain unresolved.
Access logging pairs each exact inventory bucket with its own purpose
prefix on the dedicated SSE-S3 target. SSE-C is blocked. Omitted headers
use bucket defaults. Explicit KMS requests require the full approved CMK
ARN and aws:kms together.

`storage_reference_candidate` has `schema_version = 1`, `status = "BLOCKED"`
and scope fields `project`, `environment`, `partition` (aws), `account_id`
and `region` (ca-central-1). Its purpose-keyed `buckets` map contains only
`bucket_name` and `bucket_arn`. Null inventory yields an empty map.
Unknown identities remain unknown. This unpublished candidate grants no
access and provides no readiness receipt. B09/B10 must bind selection,
scope, State lineage and serial, source version and independent evidence.

## Domain binding and conditional failure storage (08B-2)

Supply the key-ref payload with exactly logs, data, ops, security, backup
and eks-secrets. Each record has a full `key_arn` and `alias_name` equal
to `alias/<project>-dev-kms-<domain>`. The table above defines the root
mapping. No legacy three-key input or AWS-managed fallback exists. DEV's
default AWS-managed mode cannot supply this CMK-only inventory. The KMS
root remains null-only. Neither syntax nor deterministic naming proves
identity. Preserve the disabled operational input while O-06 remains open.

Seven purposes remain when an inventory omits failure_delivery. A nonempty
subset of logs, siem and nr-metrics in `purposes` adds one versioned bucket.
Supply approved positive integer `expiration_days` and `noncurrent_days`
with noncurrent no greater than expiration. The root sends access logs to
access-logs and inherits seven-day multipart cleanup. No Object Lock,
EventBridge, backup tag, generic access, implicit replay or delete grant.
Never substitute an audit, raw data or external bucket. New Relic O-24
uses the project/environment-prefixed nr-metrics path.

Each inventory entry and the BLOCKED candidate expose
`failure_delivery_bindings` keyed by selected purpose with bucket_arn,
kms_key_arn, prefix and role_arn. The candidate also reports
`kms_domain_by_purpose` for CMK buckets. Null inventory yields empty maps.
B09/B10 must reconcile selection, approved retention, actual key and alias
identity, policy purposes and trusted producer evidence before use.
Legacy KMS metadata remains incomplete. B08F/B08G/B11 must resolve audit
delivery, named role and truststore access, backup grants, restore evidence,
secret permissions and provisioning. No migration or re-encryption is
authorized. Existing State and key changes need separate approval.

## Audit delivery candidate

`audit_delivery_reference_candidate` combines the audit bucket identity with
configured encryption, retention and source lists. Empty lists grant no
delivery. The legacy Config inventory pointer cannot establish readiness.
Config delivery does not support Object Lock default retention. STG retains
30 days and PROD 365 days in GOVERNANCE mode. Both require a separate
destination decision with equivalent protection. Only DEV without default
retention is a candidate. No bucket or policy is added. Actual bucket settings,
service permissions and the empty-prefix policy require independent readback.
