mock_provider "aws" {}

variables {
  scope = { project = "fixture", environment = "dev", partition = "aws", region = "ca-central-1", account_id = "000000000000" }
}

run "disabled_inventory" {
  command = plan
  assert {
    condition     = length(aws_cloudwatch_event_bus.this) == 0 && length(aws_cloudwatch_event_archive.this) == 0 && length(aws_sqs_queue.this) == 0 && length(aws_sns_topic.this) == 0 && length(aws_pipes_pipe.operations) == 0
    error_message = "Unexpected draft resource inventory or contract."
  }
}
