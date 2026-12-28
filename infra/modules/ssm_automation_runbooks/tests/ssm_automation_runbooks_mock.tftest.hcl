# Pre-implementation native test candidate (not run). Mock provider only; synthetic
# account 000000000000.
mock_provider "aws" {
  mock_data "aws_iam_policy_document" {
    defaults = { json = "{\"Version\":\"2012-10-17\",\"Statement\":[]}" }
  }
}

variables {
  expected_scope = { environment = "prod", partition = "aws", region = "ca-central-1", account_id = "000000000000" }
  name_prefix    = "test-prod"
  asg_refresh    = { asg_names = ["test-prod-asg-web"] }
  db_snapshot    = { kind = "cluster", identifiers = ["test-prod-rds-app"] }
  approval = {
    approver_arns = ["arn:aws:iam::000000000000:role/test-prod-role-approver"]
    topic_arn     = "arn:aws:sns:ca-central-1:000000000000:test-prod-sns-approval"
  }
}

run "documents_and_approval" {
  command = plan

  assert {
    condition     = aws_ssm_document.this["asg-refresh"].name == "test-prod-ssm-asg-refresh" && aws_ssm_document.this["db-snapshot"].document_type == "Automation"
    error_message = "Both runbooks are Automation documents named <prefix>-ssm-<purpose>."
  }
  assert {
    condition     = jsondecode(aws_ssm_document.this["db-snapshot"].content).mainSteps[0].action == "aws:approve" && jsondecode(aws_ssm_document.this["db-snapshot"].content).mainSteps[1].inputs.Api == "CreateDBClusterSnapshot"
    error_message = "The approval step precedes the cluster snapshot."
  }
  assert {
    condition     = jsondecode(aws_ssm_document.this["db-snapshot"].content).mainSteps[1].inputs.DBClusterSnapshotIdentifier == "{{ Identifier }}-pc-{{ automation:EXECUTION_ID }}"
    error_message = "The snapshot name of a cluster leaves 23 characters for the cluster name."
  }
  assert {
    condition     = jsondecode(aws_ssm_document.this["asg-refresh"].content).parameters.AutoScalingGroupName.allowedValues == ["test-prod-asg-web"]
    error_message = "Only the named groups can be refreshed."
  }
}

run "dev_without_approval" {
  command = plan
  variables {
    expected_scope = { environment = "dev", partition = "aws", region = "ca-central-1", account_id = "000000000000" }
    name_prefix    = "test-dev"
    approval       = null
    db_snapshot    = null
  }

  assert {
    condition     = jsondecode(aws_ssm_document.this["asg-refresh"].content).mainSteps[0].name == "startRefresh" && length(aws_ssm_document.this) == 1
    error_message = "Without approval the refresh starts directly."
  }
}

run "rejects_low_min_healthy" {
  command = plan
  variables {
    asg_refresh = { asg_names = ["test-prod-asg-web"], min_healthy_percentage = 20 }
  }
  expect_failures = [var.asg_refresh]
}

run "rejects_reserved_prefix" {
  command = plan
  variables {
    name_prefix = "aws-prod"
  }
  expect_failures = [var.name_prefix]
}
