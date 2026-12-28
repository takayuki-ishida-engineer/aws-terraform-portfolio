# Pre-implementation native test candidate (not run). Mock provider only.
mock_provider "aws" {
  mock_data "aws_region" {
    defaults = {
      region = "ca-central-1"
    }
  }
}

variables {
  name_prefix = "test-dev"
  stateful_rule_groups = [
    { arn = "arn:aws:network-firewall:ca-central-1:000000000000:stateful-rulegroup/test-dev-nfw-egress-allowlist", priority = 10 },
  ]
}

run "strict_order_deny_by_default" {
  command = plan

  assert {
    condition     = aws_networkfirewall_firewall_policy.this.name == "test-dev-nfw-policy-egress" && aws_networkfirewall_firewall_policy.this.tags["service"] == "nfw"
    error_message = "Policy must be <prefix>-nfw-policy-egress with service tag nfw."
  }
  assert {
    condition     = aws_networkfirewall_firewall_policy.this.firewall_policy[0].stateful_engine_options[0].rule_order == "STRICT_ORDER"
    error_message = "The policy must evaluate stateful rules in strict order."
  }
  assert {
    condition     = toset(aws_networkfirewall_firewall_policy.this.firewall_policy[0].stateful_default_actions) == toset(["aws:drop_established", "aws:alert_established"])
    error_message = "Unmatched established traffic must be dropped and alerted by default."
  }
  assert {
    condition     = aws_networkfirewall_firewall_policy.this.firewall_policy[0].stateful_engine_options[0].stream_exception_policy == "REJECT"
    error_message = "Midstream flows are rejected by default."
  }
  assert {
    condition     = toset(aws_networkfirewall_firewall_policy.this.firewall_policy[0].stateless_default_actions) == toset(["aws:forward_to_sfe"])
    error_message = "Stateless traffic must be forwarded to the stateful engine."
  }
  assert {
    condition     = length(aws_networkfirewall_firewall_policy.this.firewall_policy[0].stateful_rule_group_reference) == 1 && length(aws_networkfirewall_firewall_policy.this.encryption_configuration) == 0 && length(aws_networkfirewall_firewall_policy.this.firewall_policy[0].policy_variables) == 0
    error_message = "Only the customer group is referenced; no CMK or HOME_NET override by default."
  }
}

run "managed_groups_follow_customer_groups" {
  command = plan
  variables {
    managed_threat_rule_groups = ["MalwareDomainsStrictOrder", "ThreatSignaturesBotnetStrictOrder"]
    kms_key_arn                = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000000"
    home_net_cidrs             = ["10.40.0.0/16"]
  }
  assert {
    condition     = output.rule_group_references[1].arn == "arn:aws:network-firewall:ca-central-1:aws-managed:stateful-rulegroup/MalwareDomainsStrictOrder" && output.rule_group_references[1].priority == 110 && output.rule_group_references[2].priority == 210
    error_message = "Managed groups must use the aws-managed Regional ARN and follow the customer priorities."
  }
  assert {
    condition     = aws_networkfirewall_firewall_policy.this.encryption_configuration[0].type == "CUSTOMER_KMS"
    error_message = "kms_key_arn must select CUSTOMER_KMS."
  }
  assert {
    condition     = one(aws_networkfirewall_firewall_policy.this.firewall_policy[0].policy_variables[0].rule_variables).key == "HOME_NET"
    error_message = "home_net_cidrs must set the policy HOME_NET variable."
  }
}

run "threat_defense_runs_first" {
  command = plan
  variables {
    active_threat_defense = true
  }
  assert {
    condition     = output.rule_group_references[0] == { arn = "arn:aws:network-firewall:ca-central-1:aws-managed:stateful-rulegroup/AttackInfrastructureStrictOrder", priority = 1 } && output.rule_group_references[1].priority == 10
    error_message = "Hostile infrastructure must be dropped before the reviewed destinations are passed."
  }
}

run "threat_defense_keeps_its_place" {
  command = plan
  variables {
    active_threat_defense = true
    stateful_rule_groups  = [{ arn = "arn:aws:network-firewall:ca-central-1:000000000000:stateful-rulegroup/a", priority = 1 }]
  }
  expect_failures = [aws_networkfirewall_firewall_policy.this]
}

run "rejects_pass_by_default" {
  command = plan
  variables {
    stateful_default_actions = ["aws:alert_strict"]
  }
  expect_failures = [var.stateful_default_actions]
}

run "rejects_duplicate_priority" {
  command = plan
  variables {
    stateful_rule_groups = [
      { arn = "arn:aws:network-firewall:ca-central-1:000000000000:stateful-rulegroup/a", priority = 10 },
      { arn = "arn:aws:network-firewall:ca-central-1:000000000000:stateful-rulegroup/b", priority = 10 },
    ]
  }
  expect_failures = [var.stateful_rule_groups]
}

run "rejects_stateless_group_arn" {
  command = plan
  variables {
    stateful_rule_groups = [
      { arn = "arn:aws:network-firewall:ca-central-1:000000000000:stateless-rulegroup/a", priority = 10 },
    ]
  }
  expect_failures = [var.stateful_rule_groups]
}

run "rejects_unknown_managed_group" {
  command = plan
  variables {
    managed_threat_rule_groups = ["ThreatSignaturesMalwareActionOrder"]
  }
  expect_failures = [var.managed_threat_rule_groups]
}
