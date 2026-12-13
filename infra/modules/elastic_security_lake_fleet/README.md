# Elastic Security Lake Fleet candidate

The inherited Elastic provider configures the default space in the existing
external-services state. One approved writer per dedicated environment cluster
owns [amazon_security_lake 2.10.1](https://github.com/elastic/integrations/tree/main/packages/amazon_security_lake).
Block activation for conflicting package ownership or incompatible versions.
No automatic adoption, force install or latest fallback. The package and Agent
Policy skip destruction. Confirm Stack support, package lock and entitlement.

The scope and configuration bind a subscriber UUID/ARN, role ARN, non-secret
External ID, matching regional SQS ARN/URL, source names, Fleet Server host
and private data output IDs. Require version 2.0 including CLOUD_TRAIL_MGMT.
B09/B10 must independently bind selection and producer identity. Names cannot
isolate environments sharing an account. Output IDs, package version, template
and stream names describe configuration only. The candidate stays NOT_READY.

The manifest input amazon_security_lake-aws-s3 enables amazon_security_lake.event.
The EventBridge parser extracts detail.bucket.name and detail.object.key from
SQS. Direct S3 polling is off. Visibility/API timeouts are 300s/120s with two
workers, single-item nonparallel decoding and forwarded package tags. The
package decodes Parquet and maps OCSF 1.1.0 to ECS. Retain duplicate custom
fields for KQL without original events. Verify installed input keys, pipeline
output, ILM via the exclusive template @custom component and effective retention.
Monitor backlog and failures and handle at-least-once duplicates.

No agent is enrolled here. B07 requires ECK Fleet Server and Agent, enrollment
secret custody outside Terraform, private CA/TLS, approved egress and short-lived
Pod Identity assuming only the generated role with External ID. Verify SQS,
S3 and KMS rights and actual delivery before activation.
