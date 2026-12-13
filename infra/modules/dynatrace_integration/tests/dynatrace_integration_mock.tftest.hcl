# Pre-implementation native test candidate (pass 11, not run). Mock providers only.
mock_provider "aws" {
  mock_data "aws_iam_policy_document" {
    defaults = { json = "{\"Version\":\"2012-10-17\",\"Statement\":[]}" }
  }
}

mock_provider "dynatrace" {
  mock_resource "dynatrace_aws_credentials" {
    defaults = {
      authentication_data = [{ account_id = "111111111111", iam_role = "test-stg-role-dynatrace", external_id = "dt-external-id-0001", access_key = null, secret_key = null, unknowns = null }]
    }
  }
}

variables {
  project                  = "test"
  environment              = "stg"
  aws_account_id           = "111111111111"
  dynatrace_principal_arns = ["arn:aws:iam::444444444444:root"]
}

run "role_based_tagged_monitoring" {
  command = plan
  assert {
    condition     = dynatrace_aws_credentials.this.tagged_only == true && dynatrace_aws_credentials.this.authentication_data[0].iam_role == "test-stg-role-dynatrace"
    error_message = "Role-based access to tagged resources only."
  }
  assert {
    condition     = length(dynatrace_alerting.this.rules[0].rule) == 4
    error_message = "One alerting rule per severity level."
  }
}

run "rejects_negative_delay" {
  command = plan
  variables {
    alerting = { performance_delay = -1 }
  }
  expect_failures = [var.alerting]
}
