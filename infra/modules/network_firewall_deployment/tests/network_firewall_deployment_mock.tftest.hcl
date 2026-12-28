# Offline plan of the PROD firewall with synthetic values and a mock provider.
mock_provider "aws" {}

variables {
  scope                     = { project = "project", environment = "prod", partition = "aws", account_id = "000000000000", region = "ca-central-1" }
  vpc_id                    = "vpc-0123456789abcdef0"
  firewall_subnet_ids_by_az = { "ca-central-1a" = "subnet-0123456789abcdef0", "ca-central-1b" = "subnet-0123456789abcdef1" }
  firewall_policy_arn       = "arn:aws:network-firewall:ca-central-1:000000000000:firewall-policy/project-prod-nfw-policy-egress"
  logs                      = { kms_key_arn = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000000" }
}

run "firewall_with_both_logs" {
  command = plan
  assert {
    condition     = aws_networkfirewall_firewall.this.name == "project-prod-nfw" && aws_networkfirewall_firewall.this.delete_protection && aws_networkfirewall_firewall.this.subnet_change_protection && length(aws_networkfirewall_firewall.this.subnet_mapping) == 2
    error_message = "The PROD firewall needs one subnet per AZ and protection against removal."
  }
  assert {
    condition     = toset([for c in one(aws_networkfirewall_logging_configuration.this.logging_configuration).log_destination_config : c.log_type]) == toset(["ALERT", "FLOW"])
    error_message = "Alert and flow logs must both be delivered."
  }
  assert {
    condition     = output.log_group_names == { alert = "/project/prod/nfw/alert", flow = "/project/prod/nfw/flow" }
    error_message = "Log groups must use the documented path form."
  }
}

run "one_az_is_refused" {
  command = plan
  variables {
    firewall_subnet_ids_by_az = { "ca-central-1a" = "subnet-0123456789abcdef0" }
  }
  expect_failures = [var.firewall_subnet_ids_by_az]
}

run "foreign_policy_is_refused" {
  command = plan
  variables {
    firewall_policy_arn = "arn:aws:network-firewall:ca-central-1:111111111111:firewall-policy/other"
  }
  expect_failures = [var.firewall_policy_arn]
}

run "short_retention_is_refused" {
  command = plan
  variables {
    logs = { retention_in_days = 30, kms_key_arn = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000000" }
  }
  expect_failures = [var.logs]
}
