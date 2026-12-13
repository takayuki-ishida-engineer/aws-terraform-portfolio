output "role_arn" {
  description = "ARN of the New Relic-assumed read role."
  value       = module.role.role_arn
}

output "linked_account_id" {
  description = "New Relic linked AWS account ID."
  value       = newrelic_cloud_aws_link_account.this.id
}

output "alert_policy_id" {
  description = "Alert policy of this environment. Notification workflows attach to it in New Relic (destinations hold vendor keys and are configured there)."
  value       = module.config.alert_policy_id
}
