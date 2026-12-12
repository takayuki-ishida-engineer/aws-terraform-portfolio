# s3_purpose_buckets (pre-implementation, pass 9)

Customer-managed purpose buckets from design page 1, "Amazon S3 - Bucket Inventory":
application data, mTLS truststore, audit, raw and processed data, Flink/Spark artifacts
and the server access log target. The bucket count is decided by the owning root
(`infra/services/<env>/<region>/storage`). Nothing here has been planned, applied or
verified against AWS.

Not created here:
- Terraform State (`tfstate_bucket`, Core) and Lambda artifacts (`s3_artifact_bucket`,
  Core).
- The MWAA DAG bucket (external owner, delivery blocked) and the Security Lake bucket
  (created by the service in the customer account).

## Effective configuration

| Setting | Value | Source |
| --- | --- | --- |
| Bucket name | `<name_prefix>-s3-<purpose>` | Module Fixed (naming rule, no uniqueness suffix) |
| Object Ownership | `BucketOwnerEnforced` (ACLs disabled) | Module Fixed |
| Block Public Access | all four on | Module Fixed |
| Default encryption | SSE-KMS with a same-account CMK, Bucket Key on | Module Default (`encryption = "kms"`) |
| SSE-S3 | only for a server access log target | Module Fixed rule; S3 logging cannot write to an SSE-KMS default-encrypted bucket |
| Transport | deny `aws:SecureTransport = false` and `s3:TlsVersion < 1.2` | Module Fixed |
| Foreign KMS key on PutObject | denied (`StringNotEqualsIfExists`) | Module Fixed |
| Versioning | on | Module Default |
| Noncurrent expiry | 90 days | Module Default |
| Incomplete multipart cleanup | 7 days | Module Default |
| Expiration / IA / Glacier IR transitions | none | Module Default |
| Object Lock | off; GOVERNANCE or COMPLIANCE with 1-3650 days when set | Module Default |
| EventBridge notifications | off | Module Default |
| `force_destroy` | false, plus `prevent_destroy` | Module Fixed |
| Tags | `Name`, `service = s3`, `purpose` | Module Fixed |

## Inputs

- `expected_scope`: `{environment, partition, region, account_id}`. It is a caller
  contract; the root restricts its provider with `allowed_account_ids`.
- `name_prefix`: `<project>-<env>`.
- `buckets`: map keyed by purpose. Validation:
  - purpose is 3-24 characters;
  - a `kms` bucket needs a same-account, same-Region key ARN (no alias or wildcard);
  - SSE-S3 is allowed only for an access-log target;
  - Object Lock needs versioning;
  - service writers are limited to `cloudtrail`, `config` and `access_logs`;
  - readers and writers must be same-account role ARNs;
  - `access_log_purpose` must name another bucket in the map;
  - `backup_tier` (Module Default `null`, no tag) is a short lowercase tier name, and
    needs versioning because AWS Backup for S3 requires it. The DEV storage root sets
    `standard` on `app-data` and `data-raw` (Root Override); the backup service role
    then needs a decrypt grant in the data key policy (KMS root input).

## Outputs

- `buckets`: name, ARN, encryption, KMS key and Object Lock per purpose.
- `required_kms_key_policy_statements`: the key policy grants the KMS root must add for
  service writers. This module never edits a key policy.

## Security notes

- Service delivery statements carry `aws:SourceAccount`, and `aws:SourceArn` where it is
  given. This follows AWS guidance on the confused-deputy problem for CloudTrail, Config
  and S3 server access logging.
- Bucket-policy grants to named roles complement identity policies. Both must allow.
- Cross-Region replication and disaster recovery orchestration are out of scope.
  Recovery uses AWS Backup selections on `backup=<tier>` tags (`backup_protection`).
