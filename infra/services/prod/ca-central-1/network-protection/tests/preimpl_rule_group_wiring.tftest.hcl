# Pre-implementation native test candidate (not run): the rule group wiring stays
# inert under the M2a rule.
mock_provider "aws" {}

variables {
  scope = {
    project     = "project"
    environment = "prod"
    partition   = "aws"
    account_id  = "000000000000"
    region      = "ca-central-1"
  }
}

run "rule_group_inert_by_default" {
  command = plan
  assert {
    condition     = length(output.network_firewall_rule_group_candidate) == 0
    error_message = "The rule group candidate must create nothing while its input is null."
  }
}

run "rule_group_input_refused" {
  command = plan
  variables {
    network_firewall_rule_group = {
      allowed_domains = ["registry.k8s.io"]
      home_net_cidrs  = ["10.40.0.0/16"]
    }
  }
  expect_failures = [var.network_firewall_rule_group]
}

run "firewall_policy_inert_by_default" {
  command = plan
  assert {
    condition     = length(output.network_firewall_policy_candidate) == 0
    error_message = "The firewall policy candidate must create nothing while its input is null."
  }
}

run "firewall_policy_input_refused" {
  command = plan
  variables {
    network_firewall_policy = {}
  }
  expect_failures = [var.network_firewall_policy]
}
