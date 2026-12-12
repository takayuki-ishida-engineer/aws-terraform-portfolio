output "firewall_policy_arn" {
  description = "Firewall policy ARN, the candidate firewall_policy_arn for aws_networkfirewall_firewall."
  value       = aws_networkfirewall_firewall_policy.this.arn
}

output "firewall_policy_name" {
  description = "Firewall policy name."
  value       = aws_networkfirewall_firewall_policy.this.name
}

output "rule_group_references" {
  description = "Rule group ARNs and priorities in evaluation order."
  value       = local.rule_group_references
}
