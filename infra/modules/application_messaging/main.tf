# Queues, topic and schedules of the applications. One queue per consumer, each with its own
# dead letter queue. A message is delivered at least once, so a consumer recognizes a
# repeated one by its ID.
#
#   publisher roles -> topic -> queues (raw message, filter by attribute)
#   scheduler      -> queue (a job message, never a direct call into a workload)
#   dead letters   -> stay 14 days, go back only by the approved runbook RB-07
#
# Evidence: SQS Developer Guide "Dead-letter queues", SNS Developer Guide "Fanout to Amazon
# SQS queues", EventBridge Scheduler User Guide "Universal and templated targets".

locals {
  prefix   = "${var.scope.project}-${var.scope.environment}"
  base     = "${var.scope.region}:${var.scope.account_id}"
  topic    = "arn:aws:sns:${local.base}:${local.prefix}-sns-${var.purpose}"
  names    = { for k in keys(var.queues) : k => "${local.prefix}-sqs-${k}" }
  schedule = "${local.prefix}-role-schedule-${var.purpose}"
  group    = "${local.prefix}-schedule-app-${var.purpose}"
}

resource "aws_sns_topic" "this" {
  name              = "${local.prefix}-sns-${var.purpose}"
  kms_master_key_id = var.operations_key_arn
  tags              = { Name = "${local.prefix}-sns-${var.purpose}", service = "sns" }
}

resource "aws_sns_topic_policy" "this" {
  arn = aws_sns_topic.this.arn
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Sid       = "NamedPublishers"
      Effect    = "Allow"
      Principal = { AWS = "arn:aws:iam::${var.scope.account_id}:root" }
      Action    = "sns:Publish"
      Resource  = local.topic
      Condition = { ArnEquals = { "aws:PrincipalArn" = sort(tolist(var.publisher_role_arns)) } }
    }]
  })
}

resource "aws_sqs_queue" "dead_letters" {
  for_each                          = var.queues
  name                              = "${local.names[each.key]}-dlq"
  message_retention_seconds         = 1209600
  kms_master_key_id                 = var.operations_key_arn
  kms_data_key_reuse_period_seconds = 300
  redrive_allow_policy              = jsonencode({ redrivePermission = "byQueue", sourceQueueArns = ["arn:aws:sqs:${local.base}:${local.names[each.key]}"] })
  tags                              = { Name = "${local.names[each.key]}-dlq", service = "sqs" }
}

resource "aws_sqs_queue" "this" {
  for_each                          = var.queues
  name                              = local.names[each.key]
  visibility_timeout_seconds        = each.value.visibility_seconds
  message_retention_seconds         = each.value.retention_seconds
  receive_wait_time_seconds         = 20
  kms_master_key_id                 = var.operations_key_arn
  kms_data_key_reuse_period_seconds = 300
  redrive_policy                    = jsonencode({ deadLetterTargetArn = aws_sqs_queue.dead_letters[each.key].arn, maxReceiveCount = each.value.tries })
  tags                              = { Name = local.names[each.key], service = "sqs" }
}

resource "aws_sqs_queue_policy" "this" {
  for_each  = var.queues
  queue_url = aws_sqs_queue.this[each.key].id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Sid       = "EncryptedTransport"
        Effect    = "Deny"
        Principal = "*"
        Action    = "sqs:*"
        Resource  = "arn:aws:sqs:${local.base}:${local.names[each.key]}"
        Condition = { Bool = { "aws:SecureTransport" = "false" } }
      },
      {
        Sid       = "OwnTopic"
        Effect    = "Allow"
        Principal = { Service = "sns.amazonaws.com" }
        Action    = "sqs:SendMessage"
        Resource  = "arn:aws:sqs:${local.base}:${local.names[each.key]}"
        Condition = { ArnEquals = { "aws:SourceArn" = local.topic } }
      },
    ]
  })
}

# A message that the topic could not deliver goes to the dead letters. That needs the consent of this queue.
resource "aws_sqs_queue_policy" "subscription_failure" {
  for_each  = { for k, q in var.queues : k => q if q.filter != null }
  queue_url = aws_sqs_queue.dead_letters[each.key].id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Sid       = "OwnTopicFailures"
      Effect    = "Allow"
      Principal = { Service = "sns.amazonaws.com" }
      Action    = "sqs:SendMessage"
      Resource  = "arn:aws:sqs:${local.base}:${local.names[each.key]}-dlq"
      Condition = { ArnEquals = { "aws:SourceArn" = local.topic } }
    }]
  })
}

resource "aws_sns_topic_subscription" "this" {
  for_each             = { for k, q in var.queues : k => q if q.filter != null }
  topic_arn            = aws_sns_topic.this.arn
  protocol             = "sqs"
  endpoint             = aws_sqs_queue.this[each.key].arn
  raw_message_delivery = true
  filter_policy        = each.value.filter
  redrive_policy       = jsonencode({ deadLetterTargetArn = aws_sqs_queue.dead_letters[each.key].arn })
  depends_on           = [aws_sqs_queue_policy.subscription_failure]
}

# --- Schedules ------------------------------------------------------------------------------

# The scheduler names the group, never a single schedule, when it assumes the role.
resource "aws_scheduler_schedule_group" "jobs" {
  name = local.group
  tags = { Name = local.group, service = "schedule" }
}

resource "aws_iam_role" "schedule" {
  name                 = local.schedule
  max_session_duration = 3600
  permissions_boundary = var.permissions_boundary_arn
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect    = "Allow"
      Action    = "sts:AssumeRole"
      Principal = { Service = "scheduler.amazonaws.com" }
      Condition = { StringEquals = { "aws:SourceAccount" = var.scope.account_id }, ArnEquals = { "aws:SourceArn" = "arn:aws:scheduler:${local.base}:schedule-group/${local.group}" } }
    }]
  })
  tags = { Name = local.schedule, service = "role" }
}

resource "aws_iam_role_policy" "schedule" {
  name = "${local.prefix}-policy-schedule-${var.purpose}"
  role = aws_iam_role.schedule.id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      { Sid = "SendJobs", Effect = "Allow", Action = ["sqs:SendMessage"], Resource = sort(flatten([for name in values(local.names) : ["arn:aws:sqs:${local.base}:${name}", "arn:aws:sqs:${local.base}:${name}-dlq"]])) },
      { Sid = "QueueKey", Effect = "Allow", Action = ["kms:Decrypt", "kms:GenerateDataKey"], Resource = var.operations_key_arn, Condition = { StringEquals = { "kms:ViaService" = "sqs.${var.scope.region}.amazonaws.com" } } },
    ]
  })
}

resource "aws_scheduler_schedule" "this" {
  for_each                     = var.schedules
  name                         = "${local.prefix}-schedule-${var.purpose}-${each.key}"
  group_name                   = aws_scheduler_schedule_group.jobs.name
  schedule_expression          = each.value.expression
  schedule_expression_timezone = each.value.timezone
  state                        = var.enabled ? "ENABLED" : "DISABLED"
  flexible_time_window {
    mode                      = "FLEXIBLE"
    maximum_window_in_minutes = 5
  }
  target {
    arn      = aws_sqs_queue.this[each.value.queue].arn
    role_arn = aws_iam_role.schedule.arn
    input    = jsonencode({ job = each.key, scheduled_at = "<aws.scheduler.scheduled-time>", id = "<aws.scheduler.execution-id>" })
    dead_letter_config {
      arn = aws_sqs_queue.dead_letters[each.value.queue].arn
    }
    retry_policy {
      maximum_event_age_in_seconds = 3600
      maximum_retry_attempts       = 10
    }
  }
}

# --- Alarms ---------------------------------------------------------------------------------

resource "aws_cloudwatch_metric_alarm" "this" {
  for_each = merge(
    { for k in keys(var.queues) : "${k}-dead-letters" => { queue = "${local.names[k]}-dlq", metric = "ApproximateNumberOfMessagesVisible", limit = 0, text = "Messages of ${k} could not be processed. Correct the cause, then RB-07." } },
    { for k, q in var.queues : "${k}-age" => { queue = local.names[k], metric = "ApproximateAgeOfOldestMessage", limit = q.oldest_message_seconds, text = "The consumer of ${k} is too slow or stopped." } },
  )
  alarm_name          = "${local.prefix}-alarm-messages-${each.key}"
  alarm_description   = each.value.text
  namespace           = "AWS/SQS"
  metric_name         = each.value.metric
  dimensions          = { QueueName = each.value.queue }
  statistic           = "Maximum"
  period              = 60
  evaluation_periods  = 5
  datapoints_to_alarm = 3
  threshold           = each.value.limit
  comparison_operator = "GreaterThanThreshold"
  treat_missing_data  = "notBreaching"
  actions_enabled     = var.enabled
  alarm_actions       = var.alarm_topic_arn == null ? [] : [var.alarm_topic_arn]
  tags                = { Name = "${local.prefix}-alarm-messages-${each.key}", service = "alarm" }
}
