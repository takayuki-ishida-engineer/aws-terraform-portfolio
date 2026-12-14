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
| PutObject encryption | Omit both headers for bucket defaults. Explicit CMK requests require `aws:kms` and the exact full approved key ARN together. SSE-S3 targets accept only explicit `AES256` without a key or both headers absent. | Module Fixed |
| SSE-C | Blocked on every encryption configuration | Module Fixed |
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
- `required_kms_key_policy_statements` is an incomplete legacy candidate for
  configured CloudTrail and Config sources on CMK buckets. Empty source lists
  emit no record. The KMS owner must resolve source conditions, service and
  named-role grants, backup access and encryption context, including S3 Bucket
  Key context, before activation. Never install this output as a key policy.

## Security notes

Encryption defaults precede bucket policy installation. CMK buckets reject
aliases, bare key IDs, foreign keys, AES256, DSSE and either KMS header alone.
Bucket Keys remain enabled for CMKs. Existing objects are not re-encrypted.
Review role policies and KMS authorization separately. Bucket grants do not
establish exclusive access. Copy, multipart, encryption context, delivery and
effective permissions remain unverified.

### Service delivery

Every grant requires the owning account and a matching source ARN. Each
CloudTrail or Config writer needs a nonempty list of unique sources to
receive any grant, including bucket checks. The optional prefix is empty
or up to 256 characters of slash-separated nonempty components matching
`[A-Za-z0-9_-]+`, without leading or trailing slashes. PutObject requires
`bucket-owner-full-control` with BucketOwnerEnforced. No ACL is created.

- CloudTrail uses ArnEquals with exact same-account home-Region trail ARNs
  (`arn:aws:cloudtrail:<region>:<account>:trail/<name>`, names limited to
  letters, digits, dots, underscores and hyphens), GetBucketAcl and delivery
  under `[prefix/]AWSLogs/<account>/*`. Organization paths are outside scope.
- Config uses ArnLike only for `arn:aws:config:<region>:<account>:*` in the
  configured Region and account. It receives GetBucketAcl and ListBucket,
  with delivery under `[prefix/]AWSLogs/<account>/Config/*`. The recorder
  role and actual service context require separate authorization review.
- Access logs require a separate same-account, same-Region SSE-S3 destination
  without Object Lock or its own logging. Its only service writer must be
  one `access_logs` marker with empty source list and prefix. At least one
  inventory source must reference it through `access_log_purpose`. Each
  exact source bucket ARN can deliver only to its own `<source-purpose>/`
  prefix. No wildcard source bucket is accepted. Logging depends on bucket
  policies, ownership controls and encryption.
- Cross-Region replication and disaster recovery orchestration are out of scope.
  Recovery uses AWS Backup selections on `backup=<tier>` tags (`backup_protection`).

## Failed delivery (08B-2)

Module Default `failure_delivery_purposes` is empty. Only delivery-failures
requires a nonempty subset of logs, siem and nr-metrics. Require versioning,
KMS and the access-logs target. Generic readers, writers, service writers,
Object Lock, backup tier and EventBridge are excluded.

Module Fixed grants delegate through the owning account only when
aws:PrincipalArn equals `<name_prefix>-role-firehose-<purpose>` as a full
same-account role ARN. Matching IAM is required. Bucket location and list
operations have bucket scope. GetObject, PutObject and AbortMultipartUpload
cover only failed/ and error/ beneath logs/, siem/ or
`<name_prefix>/nr-metrics/`. No deletion or replay grant is added.
Bucket Key context identifies the bucket, leaving prefix controls to S3.
Other same-account identity policies require independent review.

`failure_delivery_bindings` returns actual bucket ARN, input CMK ARN,
prefix and desired role ARN by enabled purpose, otherwise an empty map.
B09/B10 must bind the logs key and reconcile role identity and selection.
Provisioning grants and effective permissions remain blocked for B11.
