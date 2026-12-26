# Pre-implementation native test candidate (pass 11, not run). Mock provider only.
mock_provider "aws" {
  mock_data "aws_iam_policy_document" {
    defaults = { json = "{\"Version\":\"2012-10-17\",\"Statement\":[]}" }
  }
}

variables {
  name_prefix = "test-dev"
  purpose     = "newrelic"
  vendor = {
    principal_arns = ["arn:aws:iam::111111111111:root"]
    external_id    = "1234567"
  }
  read_actions = ["cloudwatch:GetMetricData", "cloudwatch:ListMetrics", "tag:GetResources"]
}

run "role_with_external_id" {
  command = plan
  assert {
    condition     = aws_iam_role.this.name == "test-dev-role-newrelic" && aws_iam_role.this.max_session_duration == 3600
    error_message = "Role name follows the naming rule and sessions stay at one hour."
  }
  assert {
    condition     = aws_iam_role_policy.deny.name == "test-dev-policy-newrelic-deny"
    error_message = "The explicit data-plane deny is always attached."
  }
}

run "accepts_the_shortest_external_id" {
  command = plan
  variables {
    vendor = { principal_arns = ["arn:aws:iam::111111111111:root"], external_id = "=/" }
  }
  assert {
    condition     = length(var.vendor.external_id) == 2 && aws_iam_role.this.max_session_duration == 3600
    error_message = "Two characters of the documented alphabet are enough."
  }
}

run "accepts_the_longest_external_id" {
  command = plan
  variables {
    vendor = { principal_arns = ["arn:aws:iam::111111111111:root"], external_id = join("", [for i in range(1224) : "a"]) }
  }
  assert {
    condition     = length(var.vendor.external_id) == 1224 && aws_iam_role.this.max_session_duration == 3600
    error_message = "1224 characters are the documented limit."
  }
}

run "rejects_an_external_id_below_the_limit" {
  command = plan
  variables {
    vendor = { principal_arns = ["arn:aws:iam::111111111111:root"], external_id = "a" }
  }
  expect_failures = [var.vendor]
}

run "rejects_an_external_id_above_the_limit" {
  command = plan
  variables {
    vendor = { principal_arns = ["arn:aws:iam::111111111111:root"], external_id = join("", [for i in range(1225) : "a"]) }
  }
  expect_failures = [var.vendor]
}

run "rejects_an_external_id_with_another_character" {
  command = plan
  variables {
    vendor = { principal_arns = ["arn:aws:iam::111111111111:root"], external_id = "1234 567" }
  }
  expect_failures = [var.vendor]
}

run "rejects_write_action" {
  command = plan
  variables {
    read_actions = ["cloudwatch:GetMetricData", "s3:PutObject"]
  }
  expect_failures = [var.read_actions]
}

run "rejects_service_wildcard" {
  command = plan
  variables {
    read_actions = ["ec2:*"]
  }
  expect_failures = [var.read_actions]
}

run "rejects_wildcard_principal" {
  command = plan
  variables {
    vendor = {
      principal_arns = ["*"]
      external_id    = "1234567"
    }
  }
  expect_failures = [var.vendor]
}
