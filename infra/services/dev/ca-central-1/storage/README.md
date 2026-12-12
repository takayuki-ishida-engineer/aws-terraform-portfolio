# DEV storage root (pre-implementation, pass 9)

Owns the customer-managed S3 bucket inventory from design page 1 through
[`s3_purpose_buckets`](../../../../modules/s3_purpose_buckets/README.md).
`s3_inventory = null` (committed) creates nothing. It has not been planned, applied or
verified against AWS. Local State, as for every DEV root.

## Selected infrastructure

| Purpose | Bucket | Encryption | Notes |
| --- | --- | --- | --- |
| `access-logs` | `<project>-dev-s3-access-logs` | SSE-S3 (Module Fixed rule for log targets) | Server access logs of every other purpose bucket |
| `audit` | `<project>-dev-s3-audit` | SSE-KMS, `audit` key | CloudTrail and Config delivery (`aws:SourceAccount`, optional `aws:SourceArn`) |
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
- the ARNs that `backup` protects.

No consumer reads this root's State. The values go into each consumer's untracked
`local.auto.tfvars` once that consumer's activation is approved.

## Inputs

- `project` and `aws_account_id` (placeholders here; real values only in local files).
- `s3_inventory`:
  - KMS key ARNs for the `data`, `audit` and `artifact` key purposes;
  - optional trail and Config source ARNs;
  - optional reader and writer role ARNs per purpose.
