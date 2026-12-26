output "rule_group_id" {
  description = "Associated rule group."
  value       = aws_route53_resolver_firewall_rule_group.this.id
}

output "association_id" {
  description = "VPC association of the rule group."
  value       = aws_route53_resolver_firewall_rule_group_association.this.id
}

output "rules" {
  description = "Rule order: priority and action per rule."
  value = merge(
    { for k, r in aws_route53_resolver_firewall_rule.managed : k => { priority = r.priority, action = r.action } },
    { for k, r in aws_route53_resolver_firewall_rule.advanced : k => { priority = r.priority, action = r.action } },
    {
      allowed         = { priority = aws_route53_resolver_firewall_rule.allowed.priority, action = aws_route53_resolver_firewall_rule.allowed.action }
      everything_else = { priority = aws_route53_resolver_firewall_rule.everything_else.priority, action = aws_route53_resolver_firewall_rule.everything_else.action }
    }
  )
}

output "allowed_entries" {
  description = "Domain list entries built from the reviewed names."
  value       = local.allowed
}
