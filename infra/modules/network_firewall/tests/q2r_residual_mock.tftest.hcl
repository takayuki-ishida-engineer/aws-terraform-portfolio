mock_provider "aws" {}

variables {
  scope = { project = "fixture", environment = "dev", partition = "aws", account_id = "000000000000", region = "ca-central-1" }
}

run "residual_positive" {
  command = plan
  variables {
    configuration = { name = "fixture-dev-firewall", vpc_id = "vpc-00000000", subnet_ids = [], rule_group_arn = "arn:aws:network-firewall:ca-central-1:000000000000:stateful-rulegroup/fixture-dev-inspection", flow_log_group = "", alert_log_group = "" }
  }
  assert {
    condition     = length(aws_networkfirewall_firewall_policy.this) == 1 && toset(aws_networkfirewall_firewall_policy.this["candidate"].firewall_policy[0].stateless_default_actions) == toset(["aws:forward_to_sfe"]) && toset(aws_networkfirewall_firewall_policy.this["candidate"].firewall_policy[0].stateless_fragment_default_actions) == toset(["aws:forward_to_sfe"]) && one(aws_networkfirewall_firewall_policy.this["candidate"].firewall_policy[0].stateful_rule_group_reference).resource_arn == var.configuration.rule_group_arn && length(aws_networkfirewall_firewall.this) == 0 && length(aws_networkfirewall_logging_configuration.this) == 0
    error_message = "The fixture must stay inside the registered synthetic resource boundary."
  }
}

run "residual_unqualified_input_rejected" {
  command = plan
  variables {
    configuration = { name = "fixture-dev-firewall", vpc_id = "vpc-00000000", subnet_ids = ["subnet-00000000"], rule_group_arn = "arn:aws:network-firewall:ca-central-1:000000000000:stateful-rulegroup/fixture-dev-inspection", flow_log_group = "", alert_log_group = "" }
  }
  expect_failures = [var.configuration]
}
