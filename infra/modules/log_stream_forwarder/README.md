# log_stream_forwarder (pre-implementation, local branch)

CloudWatch Logs subscription filters to Amazon Data Firehose to an external SIEM or
log analytics destination, with failed records backed up to S3. The log paths are wired as an M2a Closed Draft into the observability root
(`preimpl-observability.tf`, input `log_stream_forwarder`, default `null`).

| Setting | Value | Source |
| --- | --- | --- |
| Stream name | `<prefix>-firehose-<purpose>` (`purpose` = siem, logs or nr-metrics) | Module Fixed |
| Roles | `<prefix>-role-firehose-<purpose>`, `<prefix>-role-cwl-<purpose>` | Module Fixed |
| Stream encryption | SSE with the customer managed key `kms_key_arn` | Module Fixed |
| Credential source | Secrets Manager `destination_secret_arn` via `secrets_manager_configuration` (splunk, http_endpoint); IAM role and collection data access policy (opensearchserverless, `destination_secret_arn` must be null) | Module Fixed |
| Backup mode | Splunk `FailedEventsOnly`; HTTP endpoint `FailedDataOnly`; OpenSearch Serverless `FailedDocumentsOnly` | Module Fixed |
| OpenSearch Serverless delivery | VPC delivery (`vpc_config`) into the collection's VPC endpoint subnets and security groups; role grants `aoss:APIAccessAll` on the collection ARN and the Firehose VPC ENI actions | Module Fixed |
| HTTP request encoding | `GZIP` | Module Fixed |
| `destination` | required: `splunk`, `http_endpoint` or `opensearchserverless` | Root Override (required) |
| `opensearch_serverless` buffering | 5 MiB / 300 s | Module Default |
| `splunk.hec_endpoint_type` | `Raw` | Module Default |
| `splunk.hec_acknowledgment_timeout` | 600 s | Module Default |
| `http_endpoint` buffering | 4 MiB / 60 s | Module Default |
| `decompress_cloudwatch_logs` | `true` (Decompression + CloudWatchLogProcessing) | Module Default |
| `retry_duration_seconds` | 300 | Module Default |
| `log_retention_days` | 30 | Module Default |

Selection mapping:

| Selection value | destination | Endpoint source |
| --- | --- | --- |
| splunk_enterprise_security / splunk | `splunk` | Customer Splunk HEC URL |
| elastic_security / elastic_stack | Pending ECK binding | Elastic Cloud endpoints and generic HTTP do not establish self-managed ECK support |
| New Relic metrics | `http_endpoint` | Adapter selects fixed US/EU metrics URL |
| datadog_cloud_siem | `http_endpoint` | Datadog site-specific Firehose logs intake URL |
| amazon_opensearch | `opensearchserverless` | `opensearch_serverless_collection` module output (`collection_endpoint`, `collection_arn`) |
| sumo_logic_cloud_siem | not supported | Token is part of the URL; it would enter State |

Secrets Manager approach A: secret metadata comes from the `secrets_manager` module;
the HEC token or vendor key is registered outside Terraform as the vendor-documented
JSON (for example `{"api_key": "..."}` for Datadog) before the stream is used.

External activation dependencies: a destination contract and
URL, a registered secret value, a backup bucket with a policy that admits the Firehose
role, and a KMS key policy that admits Firehose, S3 and CloudWatch
Logs for this account. The Terraform principal needs `kms:CreateGrant` for stream SSE.
Splunk HEC must accept the Firehose source (indexer acknowledgment on).

Evidence (read 2026-12-11): Terraform `aws_kinesis_firehose_delivery_stream`
documentation; Amazon Data Firehose developer guide (Secrets Manager
authentication, CloudWatch Logs decompression, subscription filter delivery, HTTP
endpoint destinations).

OpenSearch Serverless: the collection's data access policy must name the Firehose role
(the observability root builds the role ARN from the naming convention, so no
dependency cycle). Firehose VPC delivery to a serverless collection and the minimum
OCU cost are NOT_VERIFIED.

Residual risk: vendor URLs were not verified against each vendor's current
documentation and are root inputs; nothing was planned, applied or delivered.


## Direct PUT metrics and backup scope

Only newrelic_metric_stream supplies nr-metrics, OpenTelemetry 1.0 and the
tenant endpoint. HTTP uses GZIP, 1 MiB / 60 s buffering and 60 s retry.
No log role, subscriptions, processors or common attributes. Register
`{"api_key":"<license key registered outside Terraform>"}` outside Terraform.
The secret and keys must match expected_scope. Grant secret decryption via
Secrets Manager with the exact secret ARN context on destination_secret_kms_key_arn.
Null means AWS-managed Secrets Manager encryption for metrics. For legacy
secret destinations only, null retains the transport key assumption pending
explicit B06B metadata and key policy review. AOSS needs no secret.

Bucket operations retain bucket scope. Object access covers only failed/
and error/ beneath logs/, siem/ or <prefix>/nr-metrics/. Require a dedicated
approved bucket, trusted ownership and region evidence and compatible bucket
and key policies. S3 ARN syntax cannot establish ownership. Firehose access
and IAM propagation remain NOT_VERIFIED. Subscription checks cover this
stream only. B06B/B09 must resolve overlap across streams.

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

The CloudWatch Logs caller policy exists only with subscriptions. No
subscription role is created for direct nr-metrics delivery.
