# Developer-access instance schedule control (pre-implementation, unverified).
#
# Target flow (docs/architecture-v2.md "DEV RDS developer-access EC2 schedule"):
#   EventBridge Scheduler -> SQS command queue -> Controller Lambda -> EC2 Start/Stop
#   Watchdog Lambda (own schedule) -> expected vs actual -> metrics, SNS
#
# Ownership: the START/STOP schedules are the O5 ssm_operations Closed Draft (it takes
# schedule_group, queue_arn and scheduler_role_arn); this module provides those three
# values, the controller, the watchdog, its own watchdog schedule and every alarm.
# Notifications go to the shared topic (O7 eventing); no topic is created here.

locals {
  account   = var.expected_scope.account_id
  region    = var.expected_scope.region
  weekdays  = join(",", var.schedule.weekdays)
  namespace = "${var.name_prefix}/instance-schedule"

  cron = {
    start = "cron(0 ${var.schedule.start_hour} ? * ${local.weekdays} *)"
    stop  = "cron(0 ${var.schedule.stop_hour} ? * ${local.weekdays} *)"
  }

  instance_arns = [for id in values(var.instance_ids) : "arn:aws:ec2:${local.region}:${local.account}:instance/${id}"]

  lambda_environment = {
    SCHEDULE_TIMEZONE      = var.schedule.timezone
    SCHEDULE_START_HOUR    = tostring(var.schedule.start_hour)
    SCHEDULE_STOP_HOUR     = tostring(var.schedule.stop_hour)
    SCHEDULE_WEEKDAYS      = local.weekdays
    SCHEDULE_GRACE_MINUTES = tostring(var.schedule.grace_minutes)
    INSTANCE_IDS           = jsonencode(values(var.instance_ids))
    METRIC_NAMESPACE       = local.namespace
  }

  # The ssm_operations Closed Draft fixes cron(0 8|19 ? * MON-FRI *) in America/Toronto.
  ssm_operations_compatible = (
    var.schedule.timezone == "America/Toronto" && var.schedule.start_hour == 8 && var.schedule.stop_hour == 19 &&
    local.weekdays == "MON,TUE,WED,THU,FRI"
  )

  queue_sse = var.queue_kms_key_arn == null ? { sqs_managed_sse_enabled = true, kms_master_key_id = null } : { sqs_managed_sse_enabled = null, kms_master_key_id = var.queue_kms_key_arn }

  tags = merge(var.tags, { service = "schedule" })
}

# --- Command queue and DLQ ---------------------------------------------------------

resource "aws_sqs_queue" "dlq" {
  name                      = "${var.name_prefix}-sqs-schedule-dlq"
  message_retention_seconds = 1209600 # 14 days, the SQS maximum, for investigation
  sqs_managed_sse_enabled   = local.queue_sse.sqs_managed_sse_enabled
  kms_master_key_id         = local.queue_sse.kms_master_key_id
  tags                      = merge(local.tags, { Name = "${var.name_prefix}-sqs-schedule-dlq", service = "sqs" })
}

resource "aws_sqs_queue" "commands" {
  name = "${var.name_prefix}-sqs-schedule"
  # Visibility 300 s = 10x the 30 s controller timeout (AWS: at least 6x for an SQS
  # event source), so a slow invocation never causes a parallel duplicate.
  visibility_timeout_seconds = 300
  # Retention above max_command_age_seconds: the controller, not SQS expiry, decides
  # staleness, so a stale command is counted instead of silently expiring.
  message_retention_seconds = var.max_command_age_seconds + 1800
  receive_wait_time_seconds = 20
  sqs_managed_sse_enabled   = local.queue_sse.sqs_managed_sse_enabled
  kms_master_key_id         = local.queue_sse.kms_master_key_id
  redrive_policy = jsonencode({
    deadLetterTargetArn = aws_sqs_queue.dlq.arn
    maxReceiveCount     = var.max_receive_count
  })
  tags = merge(local.tags, { Name = "${var.name_prefix}-sqs-schedule", service = "sqs" })
}

resource "aws_sqs_queue_redrive_allow_policy" "dlq" {
  queue_url = aws_sqs_queue.dlq.id
  redrive_allow_policy = jsonencode({
    redrivePermission = "byQueue"
    sourceQueueArns   = [aws_sqs_queue.commands.arn]
  })
}

resource "aws_sqs_queue_policy" "tls_only" {
  for_each  = { commands = aws_sqs_queue.commands, dlq = aws_sqs_queue.dlq }
  queue_url = each.value.id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Sid       = "DenyInsecureTransport"
      Effect    = "Deny"
      Principal = "*"
      Action    = "sqs:*"
      Resource  = each.value.arn
      Condition = { Bool = { "aws:SecureTransport" = "false" } }
    }]
  })
}

# --- Scheduler group and execution role --------------------------------------------

resource "aws_scheduler_schedule_group" "this" {
  name = "${var.name_prefix}-schedule-instance"
  tags = merge(local.tags, { Name = "${var.name_prefix}-schedule-instance" })
}

resource "aws_iam_role" "scheduler" {
  name                 = "${var.name_prefix}-role-schedule-instance"
  permissions_boundary = var.permissions_boundary_arn
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Sid       = "SchedulerInThisGroupOnly"
      Effect    = "Allow"
      Principal = { Service = "scheduler.amazonaws.com" }
      Action    = "sts:AssumeRole"
      Condition = {
        StringEquals = { "aws:SourceAccount" = local.account }
        ArnEquals    = { "aws:SourceArn" = aws_scheduler_schedule_group.this.arn }
      }
    }]
  })
  tags = merge(local.tags, { Name = "${var.name_prefix}-role-schedule-instance", service = "role" })
}

resource "aws_iam_role_policy" "scheduler" {
  name = "${var.name_prefix}-policy-schedule-instance"
  role = aws_iam_role.scheduler.id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = concat([
      {
        Sid      = "SendCommandsAndDeadLetters"
        Effect   = "Allow"
        Action   = ["sqs:SendMessage"]
        Resource = [aws_sqs_queue.commands.arn, aws_sqs_queue.dlq.arn]
      },
      {
        Sid      = "InvokeWatchdog"
        Effect   = "Allow"
        Action   = ["lambda:InvokeFunction"]
        Resource = [module.watchdog.function_arn]
      }],
      var.queue_kms_key_arn == null ? [] : [{
        Sid       = "QueueKeyThroughSqs"
        Effect    = "Allow"
        Action    = ["kms:GenerateDataKey", "kms:Decrypt"]
        Resource  = [var.queue_kms_key_arn]
        Condition = { StringEquals = { "kms:ViaService" = "sqs.${local.region}.amazonaws.com" } }
      }]
    )
  })
}

# --- Controller -------------------------------------------------------------------

module "controller" {
  source                   = "../lambda_workload"
  permissions_boundary_arn = var.permissions_boundary_arn

  function_name     = "${var.name_prefix}-lambda-schedule-controller"
  description       = "Developer-access instance schedule controller (SQS to EC2 Start/Stop)."
  s3_bucket         = var.lambda_artifact.s3_bucket
  s3_key            = var.lambda_artifact.s3_key
  s3_object_version = var.lambda_artifact.s3_object_version
  runtime           = "python3.13"
  handler           = "controller.handler"
  log_format        = "JSON"
  architecture      = "arm64" # Graviton: lower price per GB-second, no native dependency
  memory_size       = 128
  timeout           = 30
  environment_variables = merge(local.lambda_environment, {
    MAX_COMMAND_AGE_SECONDS = tostring(var.max_command_age_seconds)
  })
  log_group_name        = "/aws/lambda/${var.name_prefix}-lambda-schedule-controller"
  log_retention_in_days = var.log_retention_in_days
  log_kms_key_arn       = var.log_kms_key_arn
  policy_name           = "${var.name_prefix}-policy-lambda-schedule-controller"
  role_name             = "${var.name_prefix}-role-lambda-schedule-controller"
  partition             = var.expected_scope.partition
  account_id            = local.account
  region                = local.region
  tags                  = local.tags
}

# Second inline policy on the lambda_workload role: the workload permissions of this
# controller. lambda_workload keeps its own policy for logs only.
resource "aws_iam_role_policy" "controller" {
  name = "${var.name_prefix}-policy-schedule-controller"
  role = module.controller.execution_role_name
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = concat([
      {
        Sid      = "ConsumeCommands"
        Effect   = "Allow"
        Action   = ["sqs:ReceiveMessage", "sqs:DeleteMessage", "sqs:GetQueueAttributes", "sqs:ChangeMessageVisibility"]
        Resource = [aws_sqs_queue.commands.arn]
      },
      {
        Sid      = "StartStopConfiguredInstancesOnly"
        Effect   = "Allow"
        Action   = ["ec2:StartInstances", "ec2:StopInstances"]
        Resource = local.instance_arns
      },
      {
        # DescribeInstances supports no resource-level permission (Service
        # Authorization Reference, Amazon EC2); it is read-only.
        Sid      = "ReadInstanceState"
        Effect   = "Allow"
        Action   = ["ec2:DescribeInstances"]
        Resource = ["*"]
      },
      {
        Sid       = "PublishOwnMetricsOnly"
        Effect    = "Allow"
        Action    = ["cloudwatch:PutMetricData"]
        Resource  = ["*"]
        Condition = { StringEquals = { "cloudwatch:namespace" = local.namespace } }
      }],
      var.queue_kms_key_arn == null ? [] : [{
        Sid       = "QueueKeyThroughSqs"
        Effect    = "Allow"
        Action    = ["kms:Decrypt"]
        Resource  = [var.queue_kms_key_arn]
        Condition = { StringEquals = { "kms:ViaService" = "sqs.${local.region}.amazonaws.com" } }
      }],
      var.ebs_kms_key_arn == null ? [] : [{
        Sid      = "EbsKeyGrantForStartThroughEc2"
        Effect   = "Allow"
        Action   = ["kms:CreateGrant"]
        Resource = [var.ebs_kms_key_arn]
        Condition = {
          Bool         = { "kms:GrantIsForAWSResource" = "true" }
          StringEquals = { "kms:ViaService" = "ec2.${local.region}.amazonaws.com" }
        }
      }]
    )
  })
}

resource "aws_lambda_event_source_mapping" "commands" {
  event_source_arn        = aws_sqs_queue.commands.arn
  function_name           = module.controller.function_arn
  batch_size              = 1
  function_response_types = ["ReportBatchItemFailures"]
  scaling_config {
    maximum_concurrency = 2 # SQS minimum; the instance set is small and Start/Stop is idempotent
  }
  tags = merge(local.tags, { Name = "${var.name_prefix}-lambda-schedule-controller" })

  depends_on = [aws_iam_role_policy.controller]
}

# --- Watchdog ---------------------------------------------------------------------

module "watchdog" {
  source                   = "../lambda_workload"
  permissions_boundary_arn = var.permissions_boundary_arn

  function_name     = "${var.name_prefix}-lambda-schedule-watchdog"
  description       = "Developer-access instance schedule watchdog (expected vs actual)."
  s3_bucket         = var.lambda_artifact.s3_bucket
  s3_key            = var.lambda_artifact.s3_key
  s3_object_version = var.lambda_artifact.s3_object_version
  runtime           = "python3.13"
  handler           = "watchdog.handler"
  log_format        = "JSON"
  architecture      = "arm64"
  memory_size       = 128
  timeout           = 30
  environment_variables = merge(local.lambda_environment, {
    NOTIFICATION_TOPIC_ARN = var.notification_topic_arn
  })
  log_group_name        = "/aws/lambda/${var.name_prefix}-lambda-schedule-watchdog"
  log_retention_in_days = var.log_retention_in_days
  log_kms_key_arn       = var.log_kms_key_arn
  policy_name           = "${var.name_prefix}-policy-lambda-schedule-watchdog"
  role_name             = "${var.name_prefix}-role-lambda-schedule-watchdog"
  partition             = var.expected_scope.partition
  account_id            = local.account
  region                = local.region
  tags                  = local.tags
}

resource "aws_iam_role_policy" "watchdog" {
  name = "${var.name_prefix}-policy-schedule-watchdog"
  role = module.watchdog.execution_role_name
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = concat([
      {
        # Both read actions support no resource-level permission; read-only.
        Sid      = "ReadInstanceAndAgentState"
        Effect   = "Allow"
        Action   = ["ec2:DescribeInstances", "ssm:DescribeInstanceInformation"]
        Resource = ["*"]
      },
      {
        Sid       = "PublishOwnMetricsOnly"
        Effect    = "Allow"
        Action    = ["cloudwatch:PutMetricData"]
        Resource  = ["*"]
        Condition = { StringEquals = { "cloudwatch:namespace" = local.namespace } }
      },
      {
        Sid      = "NotifySharedTopic"
        Effect   = "Allow"
        Action   = ["sns:Publish"]
        Resource = [var.notification_topic_arn]
      }],
      var.notification_topic_kms_key_arn == null ? [] : [{
        Sid       = "TopicKeyThroughSns"
        Effect    = "Allow"
        Action    = ["kms:GenerateDataKey", "kms:Decrypt"]
        Resource  = [var.notification_topic_kms_key_arn]
        Condition = { StringEquals = { "kms:ViaService" = "sns.${local.region}.amazonaws.com" } }
      }]
    )
  })
}

resource "aws_scheduler_schedule" "watchdog" {
  name                         = "${var.name_prefix}-schedule-instance-watchdog"
  group_name                   = aws_scheduler_schedule_group.this.name
  schedule_expression          = "rate(${var.watchdog_rate_minutes} minutes)"
  schedule_expression_timezone = var.schedule.timezone
  flexible_time_window {
    mode = "OFF"
  }
  target {
    arn      = module.watchdog.function_arn
    role_arn = aws_iam_role.scheduler.arn
    retry_policy {
      maximum_event_age_in_seconds = 600
      maximum_retry_attempts       = 2
    }
    dead_letter_config {
      arn = aws_sqs_queue.dlq.arn
    }
  }
}

# --- Alarms -----------------------------------------------------------------------
# Every failure class of the architecture text maps to one alarm. Thresholds: any
# occurrence alarms (a two-host schedule has no noise budget); periods of 5 minutes
# keep the CloudWatch cost at the standard-resolution alarm price.

locals {
  # Uniform attributes so the map converts cleanly for for_each; dimensions are
  # map(string). Alarms on dimensionless custom metrics are separate resources below.
  alarms = {
    dlq-messages = {
      description = "Commands or watchdog invocations reached the DLQ (retries exhausted)."
      namespace   = "AWS/SQS", metric = "ApproximateNumberOfMessagesVisible", statistic = "Maximum"
      dimensions  = tomap({ QueueName = aws_sqs_queue.dlq.name }), threshold = 0
    }
    stale-commands = {
      description = "Commands wait longer than 15 minutes in the queue (controller not consuming)."
      namespace   = "AWS/SQS", metric = "ApproximateAgeOfOldestMessage", statistic = "Maximum"
      dimensions  = tomap({ QueueName = aws_sqs_queue.commands.name }), threshold = 900
    }
    controller-errors = {
      description = "Controller invocation errors or timeouts."
      namespace   = "AWS/Lambda", metric = "Errors", statistic = "Sum"
      dimensions  = tomap({ FunctionName = module.controller.function_name }), threshold = 0
    }
    controller-throttles = {
      description = "Controller throttled."
      namespace   = "AWS/Lambda", metric = "Throttles", statistic = "Sum"
      dimensions  = tomap({ FunctionName = module.controller.function_name }), threshold = 0
    }
    watchdog-errors = {
      description = "Watchdog invocation errors (including missing time zone data)."
      namespace   = "AWS/Lambda", metric = "Errors", statistic = "Sum"
      dimensions  = tomap({ FunctionName = module.watchdog.function_name }), threshold = 0
    }
    commands-rejected = {
      description = "Malformed commands were dropped."
      namespace   = local.namespace, metric = "CommandRejected", statistic = "Sum"
      dimensions  = tomap({ Operation = "unknown" }), threshold = 0
    }
    # AWS/Scheduler publishes per-group metrics with the ScheduleGroup dimension
    # (EventBridge Scheduler user guide, "Monitoring with CloudWatch"); verify the
    # dimension name before adoption.
    scheduler-target-errors = {
      description = "EventBridge Scheduler target errors in the schedule group."
      namespace   = "AWS/Scheduler", metric = "TargetErrorCount", statistic = "Sum"
      dimensions  = tomap({ ScheduleGroup = aws_scheduler_schedule_group.this.name }), threshold = 0
    }
    scheduler-dropped = {
      description = "EventBridge Scheduler dropped invocations in the schedule group."
      namespace   = "AWS/Scheduler", metric = "InvocationDroppedCount", statistic = "Sum"
      dimensions  = tomap({ ScheduleGroup = aws_scheduler_schedule_group.this.name }), threshold = 0
    }
  }
  operation_alarms = merge([
    for operation in ["start", "stop"] : {
      "${operation}-failed" = { metric = "CommandFailed", operation = operation, description = "${operation} command failed (retried, then dead-lettered)." }
      "${operation}-stale"  = { metric = "StaleCommand", operation = operation, description = "${operation} command dropped as stale." }
    }
  ]...)
}

resource "aws_cloudwatch_metric_alarm" "this" {
  for_each = local.alarms

  alarm_name          = "${var.name_prefix}-alarm-schedule-${each.key}"
  alarm_description   = each.value.description
  namespace           = each.value.namespace
  metric_name         = each.value.metric
  statistic           = each.value.statistic
  dimensions          = each.value.dimensions
  period              = 300
  evaluation_periods  = 1
  threshold           = each.value.threshold
  comparison_operator = "GreaterThanThreshold"
  treat_missing_data  = "notBreaching"
  alarm_actions       = [var.notification_topic_arn]
  ok_actions          = [var.notification_topic_arn]
  tags                = merge(local.tags, { Name = "${var.name_prefix}-alarm-schedule-${each.key}", service = "alarm" })
}

# Missing heartbeat for two watchdog periods: the watchdog does not run or the
# Scheduler does not deliver. Missing data is breaching on purpose.
resource "aws_cloudwatch_metric_alarm" "watchdog_heartbeat" {
  alarm_name          = "${var.name_prefix}-alarm-schedule-watchdog-heartbeat"
  alarm_description   = "Watchdog heartbeat missing for two periods (watchdog not running or Scheduler not delivering)."
  namespace           = local.namespace
  metric_name         = "Heartbeat"
  statistic           = "Sum"
  period              = var.watchdog_rate_minutes * 60
  evaluation_periods  = 2
  threshold           = 1
  comparison_operator = "LessThanThreshold"
  treat_missing_data  = "breaching"
  alarm_actions       = [var.notification_topic_arn]
  ok_actions          = [var.notification_topic_arn]
  tags                = merge(local.tags, { Name = "${var.name_prefix}-alarm-schedule-watchdog-heartbeat", service = "alarm" })
}

resource "aws_cloudwatch_metric_alarm" "schedule_drift" {
  alarm_name          = "${var.name_prefix}-alarm-schedule-drift"
  alarm_description   = "An instance is not in the scheduled state (START/STOP failed, not executed, not SSM-ready, or unexpected running)."
  namespace           = local.namespace
  metric_name         = "Drift"
  statistic           = "Maximum"
  period              = var.watchdog_rate_minutes * 60
  evaluation_periods  = 1
  threshold           = 0
  comparison_operator = "GreaterThanThreshold"
  treat_missing_data  = "notBreaching"
  alarm_actions       = [var.notification_topic_arn]
  ok_actions          = [var.notification_topic_arn]
  tags                = merge(local.tags, { Name = "${var.name_prefix}-alarm-schedule-drift", service = "alarm" })
}

resource "aws_cloudwatch_metric_alarm" "operation" {
  for_each = local.operation_alarms

  alarm_name          = "${var.name_prefix}-alarm-schedule-${each.key}"
  alarm_description   = each.value.description
  namespace           = local.namespace
  metric_name         = each.value.metric
  statistic           = "Sum"
  dimensions          = { Operation = each.value.operation }
  period              = 300
  evaluation_periods  = 1
  threshold           = 0
  comparison_operator = "GreaterThanThreshold"
  treat_missing_data  = "notBreaching"
  alarm_actions       = [var.notification_topic_arn]
  ok_actions          = [var.notification_topic_arn]
  tags                = merge(local.tags, { Name = "${var.name_prefix}-alarm-schedule-${each.key}", service = "alarm" })
}
