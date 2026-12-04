mock_provider "aws" {}

variables {
  scope = { project = "fixture", environment = "dev", partition = "aws", region = "ca-central-1", account_id = "000000000000" }
}

run "disabled_inventory" {
  command = plan
  assert {
    condition     = length(aws_cloudwatch_log_anomaly_detector.this) == 0
    error_message = "Unexpected draft resource inventory or contract."
  }
}

run "bounded_synthetic_contract" {
  command = plan
  variables {
    configuration = { log_group_arn = "arn:aws:logs:ca-central-1:000000000000:log-group:/fixture/dev/logs", detector_name = "fixture-dev-anomaly", kms_key_arn = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000000" }
  }
  assert {
    condition     = length(aws_cloudwatch_log_anomaly_detector.this) == 1 && (!aws_cloudwatch_log_anomaly_detector.this["candidate"].enabled)
    error_message = "Unexpected draft resource inventory or contract."
  }
}

run "foreign_scope_refused" {
  command = plan
  variables {
    scope         = { project = "fixture", environment = "dev", partition = "aws", region = "ca-central-1", account_id = "111111111111" }
    configuration = { log_group_arn = "arn:aws:logs:ca-central-1:000000000000:log-group:/fixture/dev/logs", detector_name = "fixture-dev-anomaly", kms_key_arn = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000000" }
  }
  expect_failures = [var.configuration]
}
