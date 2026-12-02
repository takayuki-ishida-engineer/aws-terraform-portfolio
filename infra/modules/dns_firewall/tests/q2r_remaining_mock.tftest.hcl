mock_provider "aws" {}

variables {
  scope = { project = "fixture", environment = "dev", partition = "aws", region = "ca-central-1", account_id = "000000000000" }
}

run "disabled_inventory" {
  command = plan
  assert {
    condition     = length(aws_route53_resolver_firewall_domain_list.this) == 0 && length(aws_route53_resolver_firewall_rule_group.this) == 0 && length(aws_route53_resolver_firewall_rule.this) == 0 && length(aws_route53_resolver_firewall_rule_group_association.this) == 0
    error_message = "Unexpected draft resource inventory or contract."
  }
}
