output "ilm_policy_name" {
  description = "Name of the log ILM policy; creating the policy alone does not attach it to an index or data stream."
  value       = var.logs_enabled ? elasticstack_elasticsearch_index_lifecycle.logs[0].name : null
}

output "analyst_role" {
  description = "Read-only analyst role."
  value       = var.logs_enabled ? elasticstack_elasticsearch_security_role.analyst[0].name : null
}

output "ilm_attachment_template_names" {
  description = "Explicitly configured ILM attachment template names, empty by default; not proof of effective ILM in Elasticsearch."
  value       = sort(keys(elasticstack_elasticsearch_index_template_ilm_attachment.logs))
}

output "log_data_stream_names" {
  value = sort(tolist(local.log_stream_names))
}

output "security_data_stream_name" {
  description = "Configured target only. Stream existence and ingestion remain unverified."
  value       = local.security_target_stream_name
}

output "security_ilm_policy_name" {
  value = var.security_detections ? elasticstack_elasticsearch_index_lifecycle.security[0].name : null
}

output "security_analyst_role" {
  value = var.security_detections ? elasticstack_elasticsearch_security_role.security_analyst[0].name : null
}

output "security_rule_ids" {
  value = { for k, r in elasticstack_kibana_security_detection_rule.this : k => r.id }
}

output "ai_index_name" {
  value = var.ai_search != null ? elasticstack_elasticsearch_index.ai[0].name : null
}

output "ai_reader_role" {
  value = var.ai_search != null ? elasticstack_elasticsearch_security_role.ai_reader[0].name : null
}

output "ai_writer_role" {
  value = var.ai_search != null ? elasticstack_elasticsearch_security_role.ai_writer[0].name : null
}

output "ai_embedding_model" {
  value = var.ai_search != null ? var.ai_search.embedding_model : null
}

output "ai_embedding_dimensions" {
  value = var.ai_search != null ? var.ai_search.embedding_dimensions : null
}

output "security_rule_candidates" {
  value = { for k, r in elasticstack_kibana_security_detection_rule.this : k => {
    rule_id      = r.id
    enabled      = r.enabled
    query_sha256 = sha256(r.query)
    index        = r.index
  } if var.security_external_stream != null }
}
