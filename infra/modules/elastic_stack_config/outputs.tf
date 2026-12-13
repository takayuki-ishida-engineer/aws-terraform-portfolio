output "ilm_policy_name" {
  description = "Name of the log ILM policy; creating the policy alone does not attach it to an index or data stream."
  value       = elasticstack_elasticsearch_index_lifecycle.logs.name
}

output "analyst_role" {
  description = "Read-only analyst role."
  value       = elasticstack_elasticsearch_security_role.analyst.name
}

output "ilm_attachment_template_names" {
  description = "Explicitly configured ILM attachment template names, empty by default; not proof of effective ILM in Elasticsearch."
  value       = sort(keys(elasticstack_elasticsearch_index_template_ilm_attachment.logs))
}
