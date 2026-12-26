# Offline plan of the event log group with synthetic values and a mock provider.
mock_provider "aws" {}

variables {
  scope                    = { project = "project", environment = "prod", partition = "aws", account_id = "000000000000", region = "ca-central-1" }
  kms_key_arn              = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000000"
  permissions_boundary_arn = "arn:aws:iam::000000000000:policy/project-prod-policy-boundary-service"
}

run "only_this_trail_writes_only_its_streams" {
  command = plan
  assert {
    condition     = jsondecode(aws_iam_role.delivery.assume_role_policy).Statement[0].Condition.StringEquals["aws:SourceArn"] == "arn:aws:cloudtrail:ca-central-1:000000000000:trail/project-prod-audit-trail"
    error_message = "No other trail may use the delivery role."
  }
  assert {
    condition     = jsondecode(aws_iam_role_policy.delivery.policy).Statement[0].Resource == "arn:aws:logs:ca-central-1:000000000000:log-group:/project/prod/trail/management:log-stream:000000000000_CloudTrail_ca-central-1*" && output.log_group_name == "/project/prod/trail/management"
    error_message = "The role may write the streams of this account and Region only."
  }
}

run "short_window_is_refused_in_prod" {
  command = plan
  variables {
    retention_in_days = 30
  }
  expect_failures = [var.retention_in_days]
}
