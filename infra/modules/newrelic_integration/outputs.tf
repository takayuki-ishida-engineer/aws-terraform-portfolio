output "role_arn" {
  description = "ARN of the New Relic-assumed read role."
  value       = module.role.role_arn
}

output "linked_account_id" {
  description = "Existing PULL linked account ID."
  value       = newrelic_cloud_aws_link_account.this.id
}

output "alert_policy_id" {
  description = "Alert policy of this environment. Notification workflows attach to it in New Relic (destinations hold vendor keys and are configured there)."
  value       = module.config.alert_policy_id
}

output "metric_stream_linked_account_id" {
  description = "Separate New Relic PUSH linked account ID."
  value       = newrelic_cloud_aws_link_account.push.id
}

output "metric_stream_candidate" {
  description = "Non-secret AWS delivery metadata without a readiness assertion."
  value       = module.metric_stream
}
