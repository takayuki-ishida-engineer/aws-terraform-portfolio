output "role_arn" {
  description = "ARN of the Datadog-assumed AWS role; null without AWS integration."
  value       = local.aws_integration_enabled ? module.role[0].role_arn : null
}

output "logs_index_name" {
  description = "General-purpose environment logs index name; null when disabled."
  value       = module.config.logs_index_name
}

output "monitor_ids" {
  description = "APM and Kubernetes monitor IDs; empty when APM is disabled."
  value       = module.config.monitor_ids
}

output "siem_rule_ids" {
  description = "Cloud SIEM rule IDs (empty unless cloud_siem)."
  value       = module.config.siem_rule_ids
}
