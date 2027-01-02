# Offline plan of the messages with synthetic values and a mock provider.
mock_provider "aws" {}

variables {
  scope                    = { project = "project", environment = "prod", partition = "aws", account_id = "000000000000", region = "ca-central-1" }
  purpose                  = "orders"
  operations_key_arn       = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000003"
  permissions_boundary_arn = "arn:aws:iam::000000000000:policy/project-prod-policy-boundary-service"
  publisher_role_arns      = ["arn:aws:iam::000000000000:role/project-prod-role-sample-api"]
  queues = {
    billing = { visibility_seconds = 180, filter = "{\"kind\":[\"created\"]}" }
    cleanup = { visibility_seconds = 600 }
  }
  schedules = { nightly = { expression = "cron(0 3 * * ? *)", queue = "cleanup" } }
}

run "every_queue_has_its_dead_letters" {
  command = plan
  assert {
    condition     = join(",", keys(aws_sqs_queue.dead_letters)) == "billing,cleanup" && alltrue([for q in aws_sqs_queue.this : q.kms_master_key_id == var.operations_key_arn && q.receive_wait_time_seconds == 20])
    error_message = "Queues are encrypted and have their own dead letter queue."
  }
  assert {
    condition     = join(",", keys(aws_sns_topic_subscription.this)) == "billing" && output.messaging.schedules["nightly"] == "DISABLED"
    error_message = "Only filtered consumers subscribe, and no job runs before the activation."
  }
  assert {
    condition     = output.messaging.redrive["billing"].dead_letter_arn == "arn:aws:sqs:ca-central-1:000000000000:project-prod-sqs-billing-dlq"
    error_message = "The runbook needs both queue names."
  }
  assert {
    condition = (
      join(",", keys(aws_sqs_queue_policy.subscription_failure)) == "billing" &&
      jsondecode(aws_sqs_queue_policy.subscription_failure["billing"].policy).Statement[0] == {
        Sid       = "OwnTopicFailures"
        Effect    = "Allow"
        Principal = { Service = "sns.amazonaws.com" }
        Action    = "sqs:SendMessage"
        Resource  = "arn:aws:sqs:ca-central-1:000000000000:project-prod-sqs-billing-dlq"
        Condition = { ArnEquals = { "aws:SourceArn" = "arn:aws:sns:ca-central-1:000000000000:project-prod-sns-orders" } }
      }
    )
    error_message = "Only the own topic may put undelivered messages into the dead letters of a subscriber."
  }
  assert {
    condition = (
      aws_scheduler_schedule.this["nightly"].group_name == "project-prod-schedule-app-orders" &&
      jsondecode(aws_iam_role.schedule.assume_role_policy).Statement[0].Condition == {
        StringEquals = { "aws:SourceAccount" = "000000000000" }
        ArnEquals    = { "aws:SourceArn" = "arn:aws:scheduler:ca-central-1:000000000000:schedule-group/project-prod-schedule-app-orders" }
      }
    )
    error_message = "The role trusts exactly the group of these schedules."
  }
}

run "schedule_for_a_foreign_queue_is_refused" {
  command = plan
  variables {
    schedules = { nightly = { expression = "rate(1 day)", queue = "other" } }
  }
  expect_failures = [var.schedules]
}

run "reserved_topic_name_is_refused" {
  command = plan
  variables {
    purpose = "security"
  }
  expect_failures = [var.purpose]
}
