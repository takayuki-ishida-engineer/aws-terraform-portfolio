# State machines, their starts and the alarms about them. The machines keep their history for
# 90 days; the lasting record is the operation item and the evidence object. A separate
# execution log is not written, because it would need account-wide log delivery rights.

locals {
  machine_roles = { operations = "ops-workflow", signal-intake = "ops-intake", unused-access = "ops-report", record-export = "ops-export" }
  machine_files = { operations = "approved-operation", signal-intake = "signal-intake", unused-access = "unused-access-report", record-export = "record-export" }
  schedules = {
    unused-access     = { machine = "unused-access", when = "cron(15 6 3 * ? *)", input = "{}" }
    export-findings   = { machine = "record-export", when = "cron(20 3 * * ? *)", input = jsonencode({ table = "ops-findings", window_end = "<aws.scheduler.scheduled-time>" }) }
    export-operations = { machine = "record-export", when = "cron(40 3 * * ? *)", input = jsonencode({ table = "ops-operations", window_end = "<aws.scheduler.scheduled-time>" }) }
  }
}

resource "aws_sfn_state_machine" "this" {
  for_each   = local.machines
  name       = each.value
  type       = "STANDARD"
  role_arn   = aws_iam_role.service[local.machine_roles[each.key]].arn
  definition = templatefile("${local.code}/state-machines/${local.machine_files[each.key]}.asl.json.tftpl", local.values)
  encryption_configuration {
    type                              = "CUSTOMER_MANAGED_KMS_KEY"
    kms_key_id                        = var.keys.operations
    kms_data_key_reuse_period_seconds = 300
  }
  tags       = { Name = each.value, service = "sfn" }
  depends_on = [aws_iam_role_policy.service, module.functions]
}

# --- Signals -----------------------------------------------------------------------------

# Alarms about security and about the response itself have their own paths.
resource "aws_cloudwatch_event_rule" "forward" {
  name        = "${local.prefix}-rule-ops-forward"
  description = "Operational signals of this account for the operations bus."
  state       = var.enabled ? "ENABLED" : "DISABLED"
  event_pattern = jsonencode({
    account = [local.account]
    "$or" = [
      { source = ["aws.cloudwatch"], "detail-type" = ["CloudWatch Alarm State Change"], resources = [{ prefix = "arn:aws:cloudwatch:${local.region}:${local.account}:alarm:${local.prefix}-" }],
      detail = { state = { value = ["ALARM"] }, alarmName = [{ "anything-but" = { wildcard = ["*-alarm-sec-*", "*-alarm-response-*", "*-alarm-ops-*"] } }] } },
      { source = ["aws.backup"], "detail-type" = ["Backup Job State Change", "Copy Job State Change", "Restore Job State Change"], detail = { state = ["ABORTED", "EXPIRED", "FAILED"] } },
      { source = ["aws.config"], "detail-type" = ["Config Rules Compliance Change"], detail = { newEvaluationResult = { complianceType = ["NON_COMPLIANT"] } } },
      { source = ["aws.health"], "detail-type" = ["AWS Health Event"], detail = { service = [{ "anything-but" = ["ABUSE", "RISK"] }] } },
      { source = ["aws.acm"], "detail-type" = ["ACM Certificate Approaching Expiration", "ACM Certificate Expired"] },
    ]
  })
  tags = { Name = "${local.prefix}-rule-ops-forward", service = "rule" }
}

resource "aws_cloudwatch_event_target" "forward" {
  rule      = aws_cloudwatch_event_rule.forward.name
  target_id = "operations-bus"
  arn       = local.bus_arn
  role_arn  = aws_iam_role.service["ops-events"].arn
  dead_letter_config {
    arn = aws_sqs_queue.failed_starts.arn
  }
}

resource "aws_cloudwatch_event_rule" "intake" {
  name           = local.intake_rule
  description    = "Every event of the operations bus becomes one record. The only destination of a replay."
  event_bus_name = var.event_bus_name
  event_pattern  = jsonencode({ account = [local.account] })
  state          = var.enabled ? "ENABLED" : "DISABLED"
  tags           = { Name = local.intake_rule, service = "rule" }
}

resource "aws_cloudwatch_event_target" "intake" {
  rule           = aws_cloudwatch_event_rule.intake.name
  event_bus_name = var.event_bus_name
  target_id      = "signal-intake"
  arn            = aws_sfn_state_machine.this["signal-intake"].arn
  role_arn       = aws_iam_role.service["ops-events"].arn
  retry_policy {
    maximum_event_age_in_seconds = 86400
    maximum_retry_attempts       = 185
  }
  dead_letter_config {
    arn = aws_sqs_queue.failed_starts.arn
  }
}

# The scheduler names the group, never a single schedule, when it assumes the role.
resource "aws_scheduler_schedule_group" "operations" {
  name = "${local.prefix}-schedule-ops"
  tags = { Name = "${local.prefix}-schedule-ops", service = "schedule" }
}

resource "aws_scheduler_schedule" "this" {
  for_each                     = local.schedules
  name                         = "${local.prefix}-schedule-ops-${each.key}"
  group_name                   = aws_scheduler_schedule_group.operations.name
  schedule_expression          = each.value.when
  schedule_expression_timezone = "UTC"
  state                        = var.enabled ? "ENABLED" : "DISABLED"
  flexible_time_window {
    mode = "OFF"
  }
  target {
    arn      = aws_sfn_state_machine.this[each.value.machine].arn
    role_arn = aws_iam_role.service["ops-schedule"].arn
    input    = each.value.input
    dead_letter_config {
      arn = aws_sqs_queue.failed_starts.arn
    }
    retry_policy {
      maximum_event_age_in_seconds = 3600
      maximum_retry_attempts       = 5
    }
  }
}

# Starts that EventBridge or the scheduler could not deliver. Nothing reads this queue but a person.
resource "aws_sqs_queue" "failed_starts" {
  name                              = "${local.prefix}-sqs-ops-failed-starts"
  message_retention_seconds         = 1209600
  kms_master_key_id                 = var.keys.operations
  kms_data_key_reuse_period_seconds = 300
  redrive_allow_policy              = jsonencode({ redrivePermission = "denyAll" })
  tags                              = { Name = "${local.prefix}-sqs-ops-failed-starts", service = "sqs" }
}

resource "aws_sqs_queue_policy" "failed_starts" {
  queue_url = aws_sqs_queue.failed_starts.id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Sid       = "EncryptedTransport"
        Effect    = "Deny"
        Principal = "*"
        Action    = "sqs:*"
        Resource  = local.failure_queue
        Condition = { Bool = { "aws:SecureTransport" = "false" } }
      },
      {
        Sid       = "OperationsRules"
        Effect    = "Allow"
        Principal = { Service = "events.amazonaws.com" }
        Action    = "sqs:SendMessage"
        Resource  = local.failure_queue
        Condition = { ArnLike = { "aws:SourceArn" = ["arn:aws:events:${local.region}:${local.account}:rule/${local.prefix}-rule-ops-forward", "arn:aws:events:${local.region}:${local.account}:rule/${var.event_bus_name}/${local.intake_rule}"] } }
      },
    ]
  })
}

# --- People ------------------------------------------------------------------------------

resource "aws_sns_topic" "people" {
  name              = "${local.prefix}-sns-operations"
  kms_master_key_id = var.keys.operations
  tags              = { Name = "${local.prefix}-sns-operations", service = "sns" }
}

resource "aws_sns_topic_policy" "people" {
  arn = aws_sns_topic.people.arn
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Sid       = "OperationsRoles"
        Effect    = "Allow"
        Principal = { AWS = "arn:aws:iam::${local.account}:root" }
        Action    = "sns:Publish"
        Resource  = local.topic_arn
        Condition = { ArnEquals = { "aws:PrincipalArn" = [for name in ["ops-claim", "ops-intake", "ops-report", "ops-summary"] : "arn:aws:iam::${local.account}:role/${local.prefix}-role-sec-${name}"] } }
      },
      {
        Sid       = "AlarmsOfThisAccount"
        Effect    = "Allow"
        Principal = { Service = "cloudwatch.amazonaws.com" }
        Action    = "sns:Publish"
        Resource  = local.topic_arn
        Condition = { ArnLike = { "aws:SourceArn" = "arn:aws:cloudwatch:${local.region}:${local.account}:alarm:${local.prefix}-*" }, StringEquals = { "aws:SourceAccount" = local.account } }
      },
    ]
  })
}

resource "aws_sns_topic_subscription" "people" {
  for_each  = var.recipients
  topic_arn = aws_sns_topic.people.arn
  protocol  = each.value.protocol
  endpoint  = each.value.endpoint
}

# --- Alarms ------------------------------------------------------------------------------

locals {
  alarms = merge(
    { for pair in setproduct(keys(local.machines), ["ExecutionsFailed", "ExecutionsTimedOut", "ExecutionThrottled"]) : "${pair[0]}-${lower(replace(pair[1], "/Executions?/", ""))}" => {
      namespace = "AWS/States", metric = pair[1], dimensions = { StateMachineArn = local.machine_arns[pair[0]] }, statistic = "Sum"
      text      = "The workflow ${pair[0]} did not end well. Read the execution and the operation record."
    } },
    { failed-starts = {
      namespace = "AWS/SQS", metric = "ApproximateNumberOfMessagesVisible", dimensions = { QueueName = "${local.prefix}-sqs-ops-failed-starts" }, statistic = "Maximum"
      text      = "A signal, report or export could not be started."
    } },
  )
}

resource "aws_cloudwatch_metric_alarm" "this" {
  for_each            = local.alarms
  alarm_name          = "${local.prefix}-alarm-ops-${each.key}"
  alarm_description   = each.value.text
  namespace           = each.value.namespace
  metric_name         = each.value.metric
  dimensions          = each.value.dimensions
  statistic           = each.value.statistic
  period              = 300
  evaluation_periods  = 1
  threshold           = 0
  comparison_operator = "GreaterThanThreshold"
  treat_missing_data  = "notBreaching"
  actions_enabled     = var.enabled
  alarm_actions       = [local.topic_arn]
  tags                = { Name = "${local.prefix}-alarm-ops-${each.key}", service = "alarm" }
}
