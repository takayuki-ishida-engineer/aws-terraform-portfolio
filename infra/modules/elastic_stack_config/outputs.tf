output "ilm_policy_name" {
  description = "ILM policy that the log index templates (data streams logs-<project>-<env>*) reference."
  value       = elasticstack_elasticsearch_index_lifecycle.logs.name
}

output "analyst_role" {
  description = "Read-only analyst role."
  value       = elasticstack_elasticsearch_security_role.analyst.name
}
