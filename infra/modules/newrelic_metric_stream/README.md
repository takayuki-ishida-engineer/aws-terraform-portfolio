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
