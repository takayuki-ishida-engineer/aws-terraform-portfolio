output "trail_destination" {
  description = "Both values for the prepared trail of the audit_logging module. CloudTrail needs the log stream wildcard. The names are fixed, so the plan knows them before the resources exist."
  value = {
    log_group_arn = "arn:aws:logs:${var.scope.region}:${var.scope.account_id}:log-group:${local.log_name}:*"
    role_arn      = "arn:aws:iam::${var.scope.account_id}:role/${local.prefix}-role-sec-trail-logs"
  }
  depends_on = [module.events, aws_iam_role_policy.delivery]
}

output "log_group_name" {
  description = "Management event log group, input of the log signals."
  value       = module.events.log_group_name
}
