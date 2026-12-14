# opensearch_serverless_collection (pre-implementation, local branch)

One private OpenSearch Serverless collection per responsibility. The three OpenSearch
uses in the architecture never share a domain, collection, index or policy:

| Responsibility | Technology Selection | Implementation | Root |
| --- | --- | --- | --- |
| A4 data search | (A4 capability) | managed domain `infra/modules/opensearch` (Closed Draft, unchanged) | `data-warehouse` `configuration.opensearch` |
| Log analytics | `log_analytics = amazon_opensearch` | this module, `purpose = "logs"` (TIMESERIES) | `observability` `log_analytics_collection` |
| AI search (RAG) | `ai_search = amazon_opensearch_service` | this module, `purpose = "vector"` (VECTORSEARCH) | `data-warehouse` `ai_search_collection` |

Why Serverless for the two new uses: separate capacity and policies per purpose
without a second managed-domain implementation, no node sizing, and the collection
types match the workloads (TIMESERIES for append-mostly logs, VECTORSEARCH for k-NN).

| Setting | Value | Source |
| --- | --- | --- |
| Names | `<prefix>-aoss-<purpose>` (collection, VPC endpoint and every policy); security group `<prefix>-sg-aoss-<purpose>` | Module Fixed |
| Collection type | `logs` → TIMESERIES, `vector` → VECTORSEARCH | Module Fixed |
| Encryption | customer managed key `kms_key_arn` (same account and Region) | Root input |
| Network | dedicated VPC endpoint, `AllowFromPublic = false`, that endpoint only; TCP 443 from approved security groups; no egress rule | Module Fixed |
| `dashboards_access` | `false` | Module Default |
| `standby_replicas` | `true` (DEV example `false`) | Module Default |
| Data access | writers: create/update index, read/write documents; readers: describe/read; exact role ARNs in the account | Root input |
| `retention_days` | `null`; logs only (vector refused) | Module Default |

Outputs: `collection_arn`, `collection_endpoint`, `collection_name`,
`vpc_endpoint_id`, `endpoint_security_group_id`, `required_identity_statement` (the
`aoss:APIAccessAll` statement each writer or reader role also needs).

Tests (not run): `tests/opensearch_serverless_collection_mock.tftest.hcl`, 3 positive
and 5 negative runs. Examples: `examples/{dev,stg,prod}.tfvars.example`.

Not verified: the minimum OCU charge and the Firehose VPC delivery path at run time;
index mappings and the RAG embedding pipeline are application concerns and are not
created here.

## Scoped vector access

The AI root supplies 1–64 literal names through `vector_index_names` and
requires distinct reader and writer roles. Index rules address those names
only. The IAM owner must separately allow aoss:APIAccessAll on the actual
collection ARN. The boundary output confers no permissions or readiness.

Null retains collection-wide legacy index access for direct callers. Logs
continue to use TIMESERIES, the existing retention policy and optional private
dashboards. Vector collections receive no retention policy. The AI root
disables dashboards and uses a dedicated private endpoint.
