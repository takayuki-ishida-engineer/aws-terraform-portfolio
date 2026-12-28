# Pre-implementation mock test (written, not run): mock AWS provider, synthetic
# account 000000000000, no credentials.
mock_provider "aws" {
  mock_resource "aws_sqs_queue" {
    defaults = { arn = "arn:aws:sqs:ca-central-1:000000000000:mock-queue" }
  }
  mock_resource "aws_lambda_function" {
    defaults = { arn = "arn:aws:lambda:ca-central-1:000000000000:function:mock" }
  }
  mock_resource "aws_iam_role" {
    defaults = { arn = "arn:aws:iam::000000000000:role/mock" }
  }
  mock_resource "aws_cloudwatch_log_group" {
    defaults = { arn = "arn:aws:logs:ca-central-1:000000000000:log-group:mock" }
  }
}

# The controller policy contains this queue ARN. Without a planned value the policy stays unknown.
override_resource {
  target          = aws_sqs_queue.commands
  override_during = plan
  values          = { arn = "arn:aws:sqs:ca-central-1:000000000000:project-dev-sqs-schedule" }
}

variables {
  expected_scope = { environment = "dev", partition = "aws", region = "ca-central-1", account_id = "000000000000" }
  name_prefix    = "project-dev"
  instance_ids   = { devaccess = "i-0123456789abcdef0" }
  lambda_artifact = {
    s3_bucket         = "project-dev-s3-artifacts"
    s3_key            = "lambda/instance-schedule.zip"
    s3_object_version = "3sL4kqtJlcpXroDTDmJ.rmSpXd3dIbrHY"
  }
  notification_topic_arn = "arn:aws:sns:ca-central-1:000000000000:project-dev-sns-ops"
}

run "default_schedule_matches_architecture" {
  command = plan
  assert {
    condition     = output.ssm_operations_handoff.cron_expressions.start == "cron(0 8 ? * MON,TUE,WED,THU,FRI *)" && output.ssm_operations_handoff.cron_expressions.stop == "cron(0 19 ? * MON,TUE,WED,THU,FRI *)"
    error_message = "The default schedule must be 08:00-19:00 MON-FRI."
  }
  assert {
    condition     = output.ssm_operations_handoff.compatible && output.ssm_operations_handoff.timezone == "America/Toronto"
    error_message = "The default schedule must match the ssm_operations Closed Draft."
  }
}

run "queues_encrypted_and_redriven" {
  command = plan
  assert {
    condition     = aws_sqs_queue.commands.sqs_managed_sse_enabled == true && aws_sqs_queue.dlq.sqs_managed_sse_enabled == true
    error_message = "Queues must be encrypted (SSE-SQS when no CMK is given)."
  }
  assert {
    condition     = aws_sqs_queue.commands.visibility_timeout_seconds >= 6 * 30
    error_message = "Visibility timeout must be at least 6x the controller timeout."
  }
}

run "controller_scoped_to_configured_instances" {
  command = plan
  assert {
    condition     = strcontains(aws_iam_role_policy.controller.policy, "instance/i-0123456789abcdef0") && !strcontains(aws_iam_role_policy.controller.policy, "instance/*")
    error_message = "Start/Stop must be limited to the configured instance ARNs."
  }
}

run "every_failure_class_alarmed" {
  command = plan
  assert {
    condition     = length(aws_cloudwatch_metric_alarm.this) == 8 && length(aws_cloudwatch_metric_alarm.operation) == 4
    error_message = "Expected 8 service alarms and 4 START/STOP alarms besides heartbeat and drift."
  }
  assert {
    condition     = aws_cloudwatch_metric_alarm.watchdog_heartbeat.treat_missing_data == "breaching"
    error_message = "A missing heartbeat must alarm."
  }
}

run "non_default_schedule_flagged" {
  command = plan
  variables {
    schedule = { start_hour = 7 }
  }
  assert {
    condition     = !output.ssm_operations_handoff.compatible
    error_message = "A schedule the ssm_operations Closed Draft does not implement must be flagged."
  }
}

run "bad_schedule_refused" {
  command = plan
  variables {
    schedule = { start_hour = 20, stop_hour = 19 }
  }
  expect_failures = [var.schedule]
}

run "foreign_topic_refused" {
  command = plan
  variables {
    notification_topic_arn = "arn:aws:sns:ca-central-1:111111111111:other"
  }
  expect_failures = [var.notification_topic_arn]
}
