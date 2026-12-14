# New Relic Metric Streams AWS adapter

Source candidate only. Creation can start export and incur CloudWatch,
Firehose, storage, KMS and ingestion costs immediately. Require explicit
cutover approval and duplicate-free routing before activation.

Supply name_prefix (2–20 characters), expected_scope (AWS account_id and
region matching the inherited provider), optional non-secret tags (default
empty) and newrelic_region (US or EU tenant). The current DEV provider
covers ca-central-1 only. US uses https://aws-api.newrelic.com/cloudwatch-metrics/v1
and EU uses https://aws-api.eu01.nr-data.net/cloudwatch-metrics/v1.

Use include_filters for an approved nonempty subset of AWS/ApplicationELB,
AWS/NetworkELB, AWS/ApiGateway, AWS/DynamoDB, AWS/Lambda, AWS/RDS,
AWS/Kafka and AWS/NATGateway. Empty metric sets select entire namespaces.
Linked accounts are excluded. Namespace and metric names cannot isolate
resources by tags, environment or tenant. Review overlap across the account
and region. Shared environments require approved scope, separate accounts
or a demonstrably safe metric policy.

CloudWatch writes OpenTelemetry 1.0 only to the designated Direct PUT
Firehose. No transformation, extra statistics or polling. HTTP GZIP uses
1 MiB / 60 s buffering and 60 s retry. Supply license_secret_arn for runtime
Secrets Manager access and license_secret_kms_key_arn for a customer key
(null for AWS-managed). Register the license outside Terraform as described
in [delivery](../log_stream_forwarder/README.md). Confirm backup_bucket_arn
ownership and failed/error permissions under <prefix>/nr-metrics, transport
kms_key_arn for stream, logs and backup, service grants and secret key policy.

Outputs identify both streams and roles, sorted metric_namespaces and
newrelic_region. They do not establish delivery, identity or readiness.

## Failure storage and key binding (08B-2)

Module Fixed destination `arn:aws:s3:::<name_prefix>-s3-delivery-failures`
requires the same logs-domain CMK for Firehose SSE, failed objects and the
delivery log group. B09/B10 must independently bind the selected purpose,
approved retention, actual bucket ownership, Region, key identity and
matching IAM and key policies. Name equality alone cannot authorize use.

Producer encryption grants cover only Decrypt and GenerateDataKey via
regional Firehose. The delivery role separately uses S3 with bucket ARN
context for Bucket Keys or the failed/error object paths. S3 policies
enforce prefixes when KMS sees only the bucket. Logs crypto requires the
exact delivery group context and regional Logs service. DescribeKey has
no group context. Neither role receives provisioning CreateGrant here.
Separate operator permissions, secret registration and key access, role
identity controls, log context compatibility and actual delivery remain
blocked pending approval and evidence.

O-24 requires the nr-metrics binding under `<name_prefix>/nr-metrics/`.
The metric-stream role receives no S3 or delivery log key access. Tenant
routing, duplicate prevention and license controls remain mandatory.
