# Offline plan of the rules with synthetic values and a mock provider.
mock_provider "aws" {}

variables {
  scope                    = { project = "project", environment = "prod", partition = "aws", account_id = "000000000000", region = "ca-central-1" }
  intake_queue_arn         = "arn:aws:sqs:ca-central-1:000000000000:project-prod-sqs-response"
  dead_letter_queue_arn    = "arn:aws:sqs:ca-central-1:000000000000:project-prod-sqs-response-dlq"
  notification_topic_arn   = "arn:aws:sns:ca-central-1:000000000000:project-prod-sns-security"
  secret_reader_role_arns  = ["arn:aws:iam::000000000000:role/project-prod-role-csi"]
  permissions_boundary_arn = "arn:aws:iam::000000000000:policy/project-prod-policy-boundary-service"
}

run "rules_exist_but_do_not_match_before_activation" {
  command = plan
  assert {
    condition     = length(output.rule_states) == 15 && alltrue([for s in output.rule_states : s == "DISABLED"]) && alltrue([for r in aws_cloudwatch_event_rule.global : r.state == "DISABLED"])
    error_message = "Without the activation step no rule may match."
  }
  assert {
    condition     = length(aws_cloudwatch_event_target.intake) == 15 && alltrue([for t in aws_cloudwatch_event_target.intake : one(t.dead_letter_config).arn == var.dead_letter_queue_arn])
    error_message = "Every signal reaches the intake and is kept when the delivery fails."
  }
  assert {
    condition     = join(",", keys(aws_cloudwatch_metric_alarm.failed)) == join(",", keys(output.rule_states)) && alltrue([for k, a in aws_cloudwatch_metric_alarm.unkept : a.metric_name == "InvocationsFailedToBeSentToDlq" && a.dimensions["RuleName"] == "project-prod-rule-sec-${k}" && contains(a.alarm_actions, var.notification_topic_arn)]) && length(aws_cloudwatch_metric_alarm.unkept) == 15
    error_message = "A delivery that failed and an event that no queue kept both reach people."
  }
}

run "global_signals_come_home" {
  command = plan
  assert {
    condition     = join(",", output.forwarded_from_us_east_1) == "audit-tampering,credentials-exposed,guardduty,identity-change,root-use" && alltrue([for t in aws_cloudwatch_event_target.global : t.arn == "arn:aws:events:ca-central-1:000000000000:event-bus/default" && t.region == "us-east-1"])
    error_message = "IAM, root and health events exist only in us-east-1 and must be forwarded."
  }
}

run "secret_reads_are_visible_when_enabled" {
  command = plan
  variables {
    enabled = true
  }
  assert {
    condition     = output.rule_states["secret-read"] == "ENABLED_WITH_ALL_CLOUDTRAIL_MANAGEMENT_EVENTS" && output.rule_states["guardduty"] == "ENABLED" && output.rule_states["root-use"] == "ENABLED_WITH_ALL_CLOUDTRAIL_MANAGEMENT_EVENTS" && aws_cloudwatch_event_rule.global["root-use"].state == "ENABLED_WITH_ALL_CLOUDTRAIL_MANAGEMENT_EVENTS" && aws_cloudwatch_event_rule.global["guardduty"].state == "ENABLED"
    error_message = "Secret reads and root reads require all management events. GuardDuty keeps its original state."
  }
}

run "people_get_identifiers_only" {
  command = plan
  assert {
    condition     = alltrue([for t in aws_cloudwatch_event_target.people : !strcontains(one(t.input_transformer).input_template, "detail\"") && length(one(t.input_transformer).input_paths) == 6])
    error_message = "The notification must not carry finding contents."
  }
}

run "shared_dead_letter_queue_is_refused" {
  command = plan
  variables {
    dead_letter_queue_arn = "arn:aws:sqs:ca-central-1:000000000000:project-prod-sqs-response"
  }
  expect_failures = [var.dead_letter_queue_arn]
}
