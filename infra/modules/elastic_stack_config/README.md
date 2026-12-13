# elastic_stack_config (pre-implementation, pass 11)

This module configures the ECK-managed Elasticsearch and Kibana
(`kubernetes/gitops/alternatives/eck/elastic.template.yaml`) for
`log_analytics = elastic_stack`, `ai_search = elasticsearch` and
`siem = elastic_security`.

| Resource | Purpose |
| --- | --- |
| `elasticstack_elasticsearch_index_lifecycle` | `<project>-<env>-logs`. Hot rollover at 1 day or a 50 GB primary shard, warm (read-only, force-merged) after 7 days, deleted after 30 days |
| `elasticstack_elasticsearch_index_template_ilm_attachment.logs` | Optional binding of the logs policy to each approved external template. Empty by default |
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

## ILM binding (candidate)

`ilm_attachment_template_names` defaults to an empty set. The module creates
an ILM policy, but an unattached policy does not impose retention on any log
index. A non-empty set creates the provider's ILM attachment for each explicitly
named pre-existing, externally managed log index template. Each name must be
`logs-<project>-<environment>` or start with that name followed by a hyphen.

Before separately authorizing adoption, establish that the template is owned
by the intended external writer, dedicated to this project and environment,
references its own `<template>@custom` component and has no competing Terraform
writer. Establish its exact index patterns, precedence, data stream settings,
ILM compatibility and authorization to replace the lifecycle setting. The
attachment is not appropriate for Terraform-owned templates: their owner must
set `index.lifecycle.name` directly. Do not use this candidate for shared Fleet
templates or invent template names. Existing index lifecycle changes and rollover
are not performed by this task.

The empty default and M2a root gate remain in force. This does not resolve
Elastic deployment shape, AI Search mapping, SIEM ingestion, or actual runtime
retention. All remain unverified or pending their own decisions.
