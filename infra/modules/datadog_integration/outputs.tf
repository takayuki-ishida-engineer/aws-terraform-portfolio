output "role_arn" {
  description = "ARN of the Datadog-assumed AWS role; null without AWS integration."
  value       = local.aws_integration_enabled ? module.role[0].role_arn : null
}

output "logs_index_name" {
  description = "General-purpose environment logs index name; null when disabled."
  value       = var.logs_index_enabled ? datadog_logs_index.this[0].name : null
}

output "monitor_ids" {
  description = "APM and Kubernetes monitor IDs; empty when APM is disabled."
  value = var.apm_enabled ? tomap({
    error_ratio    = datadog_monitor.error_ratio[0].id
    p95_latency    = datadog_monitor.p95_latency[0].id
    dbt_job_failed = datadog_monitor.dbt_job_failed[0].id
    crash_loop     = datadog_monitor.crash_loop[0].id
  }) : tomap({})
}

output "siem_rule_ids" {
  description = "Cloud SIEM rule IDs (empty unless cloud_siem)."
  value       = { for k, r in datadog_security_monitoring_rule.this : k => r.id }
}
