mock_provider "aws" {}

variables {
  scope = { project = "fixture", environment = "dev", partition = "aws", account_id = "000000000000", region = "ca-central-1" }
}

run "fixed_positive" {
  command = plan
  variables {
    configuration = { name = "fixture-dev-dns-firewall", vpc_id = "vpc-00000000", approved_domains = ["denied.example.invalid"] }
  }
  assert {
    condition     = length(aws_route53_resolver_firewall_rule_group_association.this) == 0 && aws_route53_resolver_firewall_rule.this["candidate"].action == "BLOCK" && aws_route53_resolver_firewall_rule.this["candidate"].block_response == "NXDOMAIN"
    error_message = "The scoped configuration must produce only its approved synthetic plan boundary."
  }
}

run "unqualified_binding_refused" {
  command = plan
  variables {
    configuration = { name = "fixture-dev-dns-firewall", vpc_id = "vpc-00000000", approved_domains = ["*"] }
  }
  expect_failures = [var.configuration]
}
