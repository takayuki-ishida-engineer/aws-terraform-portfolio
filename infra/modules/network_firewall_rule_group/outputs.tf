output "rule_group_arn" {
  description = "Stateful rule group ARN for network_firewall configuration.rule_group_arn."
  value       = aws_networkfirewall_rule_group.egress_allowlist.arn
}

output "rule_order" {
  description = "Rule evaluation order; the consuming policy must use the same order."
  value       = var.rule_order
}
