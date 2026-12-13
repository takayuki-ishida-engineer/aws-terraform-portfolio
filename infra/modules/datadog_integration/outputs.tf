output "role_arn" {
  description = "ARN of the Datadog-assumed read role."
  value       = module.role.role_arn
}

output "logs_index_name" {
  description = "Name of the environment logs index (logs tagged with the environment land in it through the env filter)."
  value       = datadog_logs_index.this.name
}

output "monitor_ids" {
  description = "Monitor IDs by purpose."
  value = {
    error_ratio    = datadog_monitor.error_ratio.id
    p95_latency    = datadog_monitor.p95_latency.id
    dbt_job_failed = datadog_monitor.dbt_job_failed.id
    crash_loop     = datadog_monitor.crash_loop.id
  }
}

output "siem_rule_ids" {
  description = "Cloud SIEM rule IDs (empty unless cloud_siem)."
  value       = { for k, r in datadog_security_monitoring_rule.this : k => r.id }
}
