# Mock-provider plans (written in pass 7, not run).
mock_provider "aws" {}

variables {
  expected_scope    = { environment = "dev", partition = "aws", region = "ca-central-1", account_id = "000000000000" }
  name_prefix       = "test-dev"
  purpose           = "helix"
  source_topic_arns = ["arn:aws:sns:ca-central-1:000000000000:test-dev-sns-alarms"]
  destination = {
    endpoint_url  = "https://events.example.invalid/api/v1/events"
    allowed_hosts = ["events.example.invalid"]
    secret_arn    = "arn:aws:secretsmanager:ca-central-1:000000000000:secret:/test/dev/helix/token-AbCdEf"
    mapping_json  = "{\"fields\":{\"msg\":\"title\",\"severity\":\"severity\"},\"static\":{\"class\":\"EVENT\"}}"
  }
  network         = { vpc_id = "vpc-0123456789abcdef0", subnet_ids = ["subnet-0123456789abcdef0"] }
  lambda_artifact = { s3_bucket = "test-dev-s3-artifacts", s3_key = "event_forwarder.zip", s3_object_version = "v1" }
  alarm_topic_arn = "arn:aws:sns:ca-central-1:000000000000:test-dev-sns-ops"
}

run "plans_queue_table_and_forwarder" {
  command = plan

  assert {
    condition     = aws_sqs_queue.events.name == "test-dev-sqs-helix" && aws_sqs_queue.dlq.name == "test-dev-sqs-helix-dlq"
    error_message = "Queues follow the naming convention."
  }
  assert {
    condition     = aws_dynamodb_table.dedupe.point_in_time_recovery[0].enabled && aws_dynamodb_table.dedupe.ttl[0].enabled
    error_message = "The dedupe table has PITR and TTL."
  }
  assert {
    condition     = aws_lambda_event_source_mapping.events.function_response_types == toset(["ReportBatchItemFailures"])
    error_message = "Partial batch failures go back to SQS."
  }
  assert {
    condition     = length(aws_sns_topic_subscription.events) == 1
    error_message = "One subscription per source topic."
  }
}

run "rejects_plain_http_destination" {
  command = plan
  variables {
    destination = { endpoint_url = "http://events.example.invalid/api", allowed_hosts = ["events.example.invalid"] }
  }
  expect_failures = [var.destination]
}

run "rejects_unlisted_host" {
  command = plan
  variables {
    destination = { endpoint_url = "https://other.example.invalid/api", allowed_hosts = ["events.example.invalid"] }
  }
  expect_failures = [var.destination]
}

run "rejects_foreign_topic" {
  command = plan
  variables {
    source_topic_arns = ["arn:aws:sns:ca-central-1:111111111111:other"]
  }
  expect_failures = [var.source_topic_arns]
}
