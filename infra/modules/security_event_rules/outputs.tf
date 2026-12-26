output "rule_arns" {
  description = "Home Region rule ARNs, for the queue and topic policies."
  value       = { for k, r in aws_cloudwatch_event_rule.this : k => r.arn }
}

output "rule_states" {
  description = "Configured state per rule."
  value       = { for k, r in aws_cloudwatch_event_rule.this : k => r.state }
}

output "forwarded_from_us_east_1" {
  description = "Rules with a forwarding copy in us-east-1."
  value       = sort(keys(aws_cloudwatch_event_rule.global))
}
