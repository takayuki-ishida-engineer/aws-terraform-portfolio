# DEV storage root (pre-implementation, pass 9)

Owns the customer-managed S3 bucket inventory from design page 1 through
[`s3_purpose_buckets`](../../../../modules/s3_purpose_buckets/README.md).
`s3_inventory = null` (committed) creates nothing. It has not been planned, applied or
verified against AWS. Local State, as for every DEV root.

## Selected infrastructure

| Purpose | Bucket | Encryption | Notes |
| --- | --- | --- | --- |
| `access-logs` | `<project>-dev-s3-access-logs` | SSE-S3 (Module Fixed rule for log targets) | Server access logs of every other purpose bucket |
| `audit` | `<project>-dev-s3-audit` | SSE-KMS, `audit` key | Empty source lists grant nothing. CloudTrail requires exact trail ARNs and Config requires its regional account service context. Both require SourceAccount. |
| `app-data` | `<project>-dev-s3-app-data` | SSE-KMS, `data` key | Application objects; access through the S3 gateway endpoint and IAM |
| `mtls-truststore` | `<project>-dev-s3-mtls-truststore` | SSE-KMS, `artifact` key | Versioned truststore object for REST API mutual TLS |
| `data-raw` | `<project>-dev-s3-data-raw` | SSE-KMS, `data` key | Firehose / MSK Connect landing zone; EventBridge notifications on |
| `data-processed` | `<project>-dev-s3-data-processed` | SSE-KMS, `data` key | EMR Serverless / Glue output; warehouse source |
| `data-artifacts` | `<project>-dev-s3-data-artifacts` | SSE-KMS, `artifact` key | Flink JARs and Spark entry points |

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
| `s3_inventory.kms_key_arns` | Required | EXTERNAL INPUT | Required explicit CMK ARNs; approved mapping to existing KMS domains and trusted binding pending B08B-2/B10. |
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

The legacy data/audit/artifact inputs still need approved mapping to the
six KMS domains logs, data, ops, security, backup and eks-secrets. DEV's
AWS-managed default remains unresolved against these explicit CMK inputs.
Legacy KMS requirements are incomplete. B08B-2 must address key ownership,
Bucket Key context and dedicated failure destinations including New Relic
O-24 without falling back to audit or data-raw. B08F/B11 must establish
service delivery, role and key permissions, name availability, retention,
copy/multipart and existing object behavior, backup access and restore
evidence. Activation remains blocked.
