# Offline plan of the protection plans with synthetic values and a mock provider.
mock_provider "aws" {}

variables {
  scope       = { project = "project", environment = "prod", partition = "aws", account_id = "000000000000", region = "ca-central-1" }
  detector_id = "00000000000000000000000000000000"
}

run "every_used_source_is_watched" {
  command = plan
  assert {
    condition     = output.features == { AI_PROTECTION = "DISABLED", EBS_MALWARE_PROTECTION = "ENABLED", LAMBDA_NETWORK_LOGS = "ENABLED", RDS_LOGIN_EVENTS = "ENABLED", RUNTIME_MONITORING = "ENABLED", S3_DATA_EVENTS = "ENABLED" }
    error_message = "All plans except the unused AI services must be on."
  }
  assert {
    condition     = { for a in aws_guardduty_detector_feature.this["RUNTIME_MONITORING"].additional_configuration : a.name => a.status } == { EC2_AGENT_MANAGEMENT = "ENABLED", ECS_FARGATE_AGENT_MANAGEMENT = "DISABLED", EKS_ADDON_MANAGEMENT = "ENABLED" }
    error_message = "GuardDuty must manage its own agents on nodes and hosts."
  }
  assert {
    condition     = join(",", output.covered_regions) == "ca-central-1,us-east-1" && length(aws_guardduty_organization_configuration.this) == 0
    error_message = "Both used Regions need a detector; the organization setting belongs to the administrator account."
  }
}

run "administrator_covers_new_accounts" {
  command = plan
  variables {
    organization_administrator = true
  }
  assert {
    condition     = aws_guardduty_organization_configuration.this[0].auto_enable_organization_members == "ALL" && aws_guardduty_organization_configuration_feature.this["EKS_AUDIT_LOGS"].auto_enable == "ALL" && aws_guardduty_organization_configuration_feature.this["AI_PROTECTION"].auto_enable == "NONE"
    error_message = "New accounts must start with the same plans."
  }
}

run "prod_without_agents_is_refused" {
  command = plan
  variables {
    automatic_agents = { ec2 = false }
  }
  expect_failures = [var.automatic_agents]
}

run "home_region_twice_is_refused" {
  command = plan
  variables {
    other_regions = ["ca-central-1"]
  }
  expect_failures = [var.other_regions]
}
