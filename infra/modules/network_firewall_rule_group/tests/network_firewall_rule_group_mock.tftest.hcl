# Pre-implementation native test candidate (not run). Mock provider only.
mock_provider "aws" {}

variables {
  name_prefix     = "test-dev"
  allowed_domains = [".amazonaws.com", "registry.k8s.io"]
  home_net_cidrs  = ["10.10.0.0/16"]
}

run "default_allowlist" {
  command = plan

  assert {
    condition     = aws_networkfirewall_rule_group.egress_allowlist.name == "test-dev-nfw-egress-allowlist" && aws_networkfirewall_rule_group.egress_allowlist.type == "STATEFUL"
    error_message = "Rule group must be the stateful <prefix>-nfw-egress-allowlist."
  }
  assert {
    condition     = aws_networkfirewall_rule_group.egress_allowlist.rule_group[0].rules_source[0].rules_source_list[0].generated_rules_type == "ALLOWLIST"
    error_message = "Generated rules must be ALLOWLIST."
  }
  assert {
    condition     = toset(aws_networkfirewall_rule_group.egress_allowlist.rule_group[0].rules_source[0].rules_source_list[0].target_types) == toset(["TLS_SNI", "HTTP_HOST"])
    error_message = "Default inspection covers TLS SNI and HTTP Host."
  }
  assert {
    condition     = one(aws_networkfirewall_rule_group.egress_allowlist.rule_group[0].rule_variables[0].ip_sets).key == "HOME_NET"
    error_message = "HOME_NET must be set explicitly."
  }
  assert {
    condition     = length(aws_networkfirewall_rule_group.egress_allowlist.encryption_configuration) == 0
    error_message = "No customer managed key by default."
  }
  assert {
    condition     = aws_networkfirewall_rule_group.egress_allowlist.tags["service"] == "nfw"
    error_message = "service tag must be nfw."
  }
}

run "customer_managed_key" {
  command = plan
  variables {
    kms_key_arn = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000000"
  }
  assert {
    condition     = aws_networkfirewall_rule_group.egress_allowlist.encryption_configuration[0].type == "CUSTOMER_KMS"
    error_message = "kms_key_arn must select CUSTOMER_KMS."
  }
}

run "rejects_wildcard_domain" {
  command = plan
  variables {
    allowed_domains = ["*.example.com"]
  }
  expect_failures = [var.allowed_domains]
}

run "rejects_url" {
  command = plan
  variables {
    allowed_domains = ["https://example.com/path"]
  }
  expect_failures = [var.allowed_domains]
}

run "rejects_empty_allowlist" {
  command = plan
  variables {
    allowed_domains = []
  }
  expect_failures = [var.allowed_domains]
}

run "rejects_any_home_net" {
  command = plan
  variables {
    home_net_cidrs = ["0.0.0.0/0"]
  }
  expect_failures = [var.home_net_cidrs]
}

run "rejects_unknown_target_type" {
  command = plan
  variables {
    target_types = ["TLS_SNI", "DNS"]
  }
  expect_failures = [var.target_types]
}

run "strict_order_for_policy_candidate" {
  command = plan
  variables {
    rule_order = "STRICT_ORDER"
  }
  assert {
    condition     = aws_networkfirewall_rule_group.egress_allowlist.rule_group[0].stateful_rule_options[0].rule_order == "STRICT_ORDER" && output.rule_order == "STRICT_ORDER"
    error_message = "rule_order must reach stateful_rule_options and the output."
  }
}

run "rejects_unknown_rule_order" {
  command = plan
  variables {
    rule_order = "ACTION_ORDER"
  }
  expect_failures = [var.rule_order]
}
