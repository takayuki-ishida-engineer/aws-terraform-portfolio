# log_stream_forwarder (pre-implementation, local branch)

CloudWatch Logs subscription filters to Amazon Data Firehose to an external SIEM or
log analytics destination, with failed records backed up to S3. Serves Technology
Selection `siem` (splunk_enterprise_security, elastic_security, datadog_cloud_siem)
and `log_analytics` (splunk, elastic_stack), and the in-account log analytics use of
Technology Selection `amazon_opensearch` through an OpenSearch Serverless TIMESERIES
collection. Wired as an M2a Closed Draft into the observability root
(`preimpl-observability.tf`, input `log_stream_forwarders`, default `null`).

| Setting | Value | Source |
| --- | --- | --- |
| Stream name | `<prefix>-firehose-<purpose>` (`purpose` = siem or logs) | Module Fixed |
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
| elastic_security / elastic_stack | `http_endpoint` | Elastic Cloud deployment Firehose endpoint |
| datadog_cloud_siem | `http_endpoint` | Datadog site-specific Firehose logs intake URL |
| amazon_opensearch | `opensearchserverless` | `opensearch_serverless_collection` module output (`collection_endpoint`, `collection_arn`) |
| sumo_logic_cloud_siem | not supported | Token is part of the URL; it would enter State |

Secrets Manager approach A: secret metadata comes from the `secrets_manager` module;
the HEC token or vendor key is registered outside Terraform as the vendor-documented
JSON (for example `{"api_key": "..."}` for Datadog) before the stream is used.

External dependencies (not available in this repository): a destination contract and
URL, a registered secret value, a backup bucket with a policy that admits the Firehose
role, and a KMS key policy that admits Firehose, S3, Secrets Manager and CloudWatch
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
