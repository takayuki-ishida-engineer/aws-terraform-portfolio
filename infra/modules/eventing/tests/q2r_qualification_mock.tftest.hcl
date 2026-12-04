mock_provider "aws" {}

variables {
  scope = { project = "fixture", environment = "dev", partition = "aws", account_id = "000000000000", region = "ca-central-1" }
}

run "fixed_positive" {
  command = plan
  variables {
    configuration = { name = "fixture-dev-eventbus", key_arn = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000001", retention_days = 7, event_pattern = "{\"source\":[\"portfolio.fixture\"]}" }
  }
  assert {
    condition     = length(aws_pipes_pipe.operations) == 0 && aws_cloudwatch_event_bus.this["candidate"].kms_key_identifier == var.configuration.key_arn && aws_sqs_queue.this["candidate"].kms_master_key_id == var.configuration.key_arn && aws_sns_topic.this["candidate"].kms_master_key_id == var.configuration.key_arn && aws_cloudwatch_event_archive.this["candidate"].retention_days == 7
    error_message = "The scoped configuration must produce only its approved synthetic plan boundary."
  }
}

run "unqualified_binding_refused" {
  command = plan
  variables {
    configuration = { name = "fixture-dev-eventbus", key_arn = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000001", retention_days = 7, event_pattern = "{}" }
  }
  expect_failures = [var.configuration]
}
