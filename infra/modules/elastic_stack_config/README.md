# elastic_stack_config

Source candidate for one ECK cluster per environment, using elasticstack
v0.17.0. The caller supplies project and environment (dev, stg or prod).
Below, BASE means <project>-<environment>. Select at least one capability.
The root remains M2a blocked. Operator API keys stay outside state and the
root verifies TLS with the approved CA. No users, credentials or role bindings
are created. Check combined grants across all assigned roles.

## Logs

`logs_enabled` defaults true. The BASE-logs ILM uses `lifecycle_policy`
defaults of rollover_max_age 1d, rollover_max_primary_shard_gb 50,
warm_after_days 7 (read-only and force merge), retention_days 30.
BASE-analyst keeps cluster monitor and read/view_index_metadata on exact
log streams only. The existing ILM and role have moved declarations for
count index zero. No state operation is performed.

Both `ilm_attachment_template_names` and `external_log_data_stream_names`
default empty and must stay empty with logs disabled. When enabled:

- Both empty selects the managed logs-BASE-application template and stream.
- Both nonempty selects external mode. Supply exact logs-BASE or logs-BASE-…
  names independently for templates and streams. Attachment names alone no
  longer suffice. No wildcard, stream inference, adoption or import.

Before separately authorizing attachments, establish that the template is owned
by the intended external writer, dedicated to this project and environment,
references its own `<template>@custom` component and has no competing Terraform
writer. Establish its exact index patterns, precedence, data stream settings,
ILM compatibility and authorization to replace the lifecycle setting. The
attachment is not appropriate for Terraform-owned templates: their owner must
set `index.lifecycle.name` directly. Do not use this candidate for shared Fleet
templates or invent template names. Existing index lifecycle changes and rollover
are not performed by this task.
Confirm stream ownership and matches separately. Configured names cannot
establish effective retention.

## Security

`security_detections` defaults false. With security_external_stream null, selected security-BASE-events
has its own template, stream and BASE-security ILM with the same hot rollover
inputs and no warm phase. `security_retention_days` defaults to 365 positive
whole days. BASE-security-analyst grants only read/view_index_metadata on
that stream. Kibana spaces and detection administration require separate grants.

`security_rules` defaults to an empty map and must be nonempty exactly when
selected. Supply stable keys and reviewed non-secret name, description, KQL
query, severity (low through critical), integer risk (0–100) and tags.
Enabled query rules target that stream every 5 minutes over 15 minutes,
up to 100 signals, with project and environment tags. B06 must bind exact
producers and consumers, check ECS fields after transformation, delivery
overlap and native security entitlement. Rule presence cannot establish coverage.

Both managed templates use the exact stream name at priority 501 to precede
standard log templates, with only @timestamp mapped as date and the respective
ILM setting. Review collisions including Fleet, lifecycle and ownership before
activation. Never overwrite an unowned template. Switching modes or disabling
capabilities may require destructive changes. Managed streams use prevent_destroy.

## Vector search

`ai_search` defaults null. Supply an approved non-secret embedding_model
identifier and integer embedding_dimensions (1–4096, 8.19 candidate bound).
ai-BASE-documents records model metadata and indexes a cosine dense_vector
embedding. BASE-ai-reader grants read and BASE-ai-writer grants index for
upserts, both with view_index_metadata on this index only. Neither grants
cluster privileges, deletion or management. No inference service is provisioned.
No existing index reuse. Provider deletion protection and prevent_destroy
are safeguards, not migration approval or guarantees after block removal.
Model or dimension changes may require a separately approved versioned reindex.

## Outputs and dependencies

- Logs expose `ilm_policy_name`, `analyst_role`, `ilm_attachment_template_names`
  and sorted `log_data_stream_names`.
- Security exposes `security_data_stream_name`, `security_ilm_policy_name`,
  `security_analyst_role` and `security_rule_ids` keyed by rule.
- AI exposes `ai_index_name`, `ai_reader_role`, `ai_writer_role`,
  `ai_embedding_model` and `ai_embedding_dimensions`.

Disabled capabilities return null scalars and empty collections. B07 must
confirm ECK/server compatibility, TLS and identity. B08 owns model, dimensions,
encoding, similarity, document IDs/content/metadata and application bindings.
B09 owns authoritative capability selection and B10 scope and readiness.
All deployment behavior remains unverified.

## External security storage

With detections enabled, security_external_stream accepts data_stream_name
(logs-DATASET-NAMESPACE, BASE hyphens replaced by underscores for NAMESPACE)
and its exact index_template_name (logs-DATASET). The integration owns the
stream, template and pipeline. Only the security ILM attaches via the template's
@custom component. Confirm that reference, sole lifecycle writer, exclusive
environment cluster, absence of other namespaces sharing the template and
effective retention before activation. Otherwise block attachment.

The analyst and KQL rules target only security_data_stream_name. This output
identifies the configured target even before ingestion. Verify mappings and
permissions independently. Changing a populated managed stream requires
separate migration, retention and state approval. Preserve prevent_destroy.
