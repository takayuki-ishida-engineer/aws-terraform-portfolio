mock_provider "aws" {}

variables {
  scope = { project = "fixture", environment = "dev", partition = "aws", region = "ca-central-1", account_id = "000000000000" }
}

run "disabled_inventory" {
  command = plan
  assert {
    condition     = length(aws_cloudwatch_metric_alarm.this) == 0 && length(aws_cloudwatch_composite_alarm.this) == 0
    error_message = "Unexpected draft resource inventory or contract."
  }
}

run "bounded_synthetic_contract" {
  command = plan
  variables {
    configuration = { name = "fixture-dev-alarm", namespace = "Portfolio/Fixture", metric_name = "Errors", dimensions = {}, threshold = 1, action_arns = [], suppressor_arn = "arn:aws:cloudwatch:ca-central-1:000000000000:alarm:fixture-suppressor" }
  }
  assert {
    condition     = length(aws_cloudwatch_metric_alarm.this) == 1 && length(aws_cloudwatch_composite_alarm.this) == 1 && (!aws_cloudwatch_metric_alarm.this["candidate"].actions_enabled && !aws_cloudwatch_composite_alarm.this["candidate"].actions_enabled)
    error_message = "Unexpected draft resource inventory or contract."
  }
}

run "foreign_scope_refused" {
  command = plan
  variables {
    scope         = { project = "fixture", environment = "dev", partition = "aws", region = "ca-central-1", account_id = "111111111111" }
    configuration = { name = "fixture-dev-alarm", namespace = "Portfolio/Fixture", metric_name = "Errors", dimensions = {}, threshold = 1, action_arns = [], suppressor_arn = "arn:aws:cloudwatch:ca-central-1:000000000000:alarm:fixture-suppressor" }
  }
  expect_failures = [var.configuration]
}
