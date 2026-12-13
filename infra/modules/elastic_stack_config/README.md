# elastic_stack_config (pre-implementation, pass 11)

This module configures the ECK-managed Elasticsearch and Kibana
(`kubernetes/gitops/alternatives/eck/elastic.template.yaml`) for
`log_analytics = elastic_stack`, `ai_search = elasticsearch` and
`siem = elastic_security`.

| Resource | Purpose |
| --- | --- |
| `elasticstack_elasticsearch_index_lifecycle` | `<project>-<env>-logs`. Hot rollover at 1 day or a 50 GB primary shard, warm (read-only, force-merged) after 7 days, deleted after 30 days |
| `elasticstack_elasticsearch_security_role` | `<project>-<env>-analyst`: read and view metadata on `logs-<project>-<env>*` only |
| `elasticstack_kibana_security_detection_rule` (optional) | CloudTrail detections every 5 min over 15 min |

## Effective configuration

| Setting | Value | Source | Reason |
| --- | --- | --- | --- |
| Rollover | 1 d / 50 GB primary shard | Module Default | Elastic's shard size guidance |
| Warm / delete | 7 d / 30 d | Module Default | Portfolio log look-back against storage cost |
| Detection schedule | every 5 min over 15 min, at most 100 signals | Module Fixed | Overlap absorbs ingest delay |
| Authentication | API key from the operator environment | Root | No credential in state |
| TLS | ECK CA (`ca_file`), verification on | Root Override | Certificate verification is never disabled |

The AI search (vector) index mapping depends on the embedding model of the RAG
pipeline. It is an external specification (EXTERNAL_SPECIFICATION_REQUIRED) and is not
created here.
