output "alert_policy_id" {
  description = "Alert policy of this environment. Notification workflows attach to it in New Relic (destinations hold vendor keys and are configured there)."
  value       = newrelic_alert_policy.this.id
}

output "alert_condition_ids" {
  description = "NRQL alert condition IDs by purpose."
  value       = { for k, c in newrelic_nrql_alert_condition.this : k => c.id }
}
