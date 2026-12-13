# saas_integration_role (pre-implementation, pass 11)

This module creates a cross-account read role that a SaaS observability or SIEM vendor
assumes. The vendor modules use it: `datadog_integration`, `newrelic_integration`,
`splunk_observability_integration`, `dynatrace_integration` and `sumologic_integration`.
It creates no access keys, so no credential ever reaches Terraform state.

| Resource | Purpose |
| --- | --- |
| `aws_iam_role.this` | `<name_prefix>-role-<purpose>`. Trusts only the vendor principals the vendor documents, and only with `sts:ExternalId`. Sessions last 1 hour |
| `aws_iam_role_policy.read` | The vendor's documented read actions, plus optional object reads on named log buckets and KMS decrypt through S3 |
| `aws_iam_role_policy.deny` | Explicit deny on data-plane reads (DynamoDB items, Kinesis records, SQS messages, Lambda code, query results). Also denies secret values and SSM parameters, objects outside the named buckets and KMS decrypt outside the named keys |

## Effective configuration

| Setting | Value | Source | Reason |
| --- | --- | --- | --- |
| External ID condition | always required | Module Fixed | Confused-deputy protection (IAM User Guide, third-party access) |
| `max_session_duration` | 3600 s | Module Fixed | AWS default. Vendors re-assume when the session ends |
| Allowed actions | read-only actions only (validated) | Root Override (`read_actions`) | Least privilege. Each vendor's list comes from its documentation or provider data source |
| Data-plane deny | always | Module Fixed | Defense in depth. It still holds if a broader policy is attached later |
| `s3_read` | `null` | Module Default | Only collectors that pull from S3 (Sumo Logic CloudTrail source) need it |
| `permissions_boundary_arn` | `null` | Module Default | Account baseline input |

Vendor principals and external IDs are external inputs: the documented vendor account or
role, and the external ID that the vendor issues. The module invents neither.

## S3 and KMS scope

Without `s3_read`, the role explicitly denies all `GetObject` and
`GetObjectVersion` requests. With it, each named bucket uses every required
prefix pattern (for example `AWSLogs/000000000000/CloudTrail/*`). The set must
be nonempty and only the final star is allowed as a wildcard. Object reads
outside those paths are explicitly denied. Sumo supplies a wildcard-free
CloudTrail path ending in a slash and appends the star.

With S3 collection enabled, the module moves exact `s3:GetBucketLocation`
out of the generic grant and scopes it to the named buckets. The dedicated
list grant requires a matching `s3:prefix` for both objects and versions.
Other policies can still grant broader listing. Vendor listing behavior
remains unverified.

Without named keys the role denies all `kms:Decrypt` requests. With keys it
denies decrypt outside that set and requires regional S3 via `kms:ViaService`
on those keys, including an explicit denial of direct decrypt. Encryption
context restrictions await bucket key and usage decisions. Vendor action
sets, principal selection and permissions boundaries remain outside this
change. These controls provide no general assurance of vendor security.
