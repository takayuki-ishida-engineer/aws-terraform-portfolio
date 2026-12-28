output "service_id" {
  description = "PagerDuty service ID; the operator adds the Events API v2 integration to it."
  value       = pagerduty_service.this.id
}

output "escalation_policy_id" {
  description = "Escalation policy ID."
  value       = pagerduty_escalation_policy.this.id
}
