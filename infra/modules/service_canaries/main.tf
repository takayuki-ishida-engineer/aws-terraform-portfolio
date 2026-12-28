# Checks of the public entrances from outside (CloudFront and the API health endpoint). The
# fixture-only synthetics_canary module stays unchanged.
#
# The script sends one GET without credentials and stores neither headers nor body
# (ops/canaries/canary.js). Results go to an own bucket with the logs key and expire. A
# withdrawn runtime version stops updates and later the canary, so the day of the next review
# is an input and part of the readback.
#
# Cost factors: every run, the results and the Lambda behind it.
#
# Evidence: CloudWatch User Guide "Required roles and permissions for canaries", "Library
# versions of CloudWatch Synthetics" (runtime names, new package names), "Encrypting canary
# artifacts".

locals {
  prefix = "${var.scope.project}-${var.scope.environment}"
  base   = "${var.scope.region}:${var.scope.account_id}"
  # A canary name has at most 21 characters in older runtimes and is part of the log group name.
  names  = { for k in keys(var.canaries) : k => "${var.scope.project}-${k}" }
  bucket = "arn:aws:s3:::${var.results.bucket_name}"
}

resource "aws_iam_role" "canary" {
  for_each             = var.canaries
  name                 = "${local.prefix}-role-canary-${each.key}"
  max_session_duration = 3600
  permissions_boundary = var.permissions_boundary_arn
  assume_role_policy = jsonencode({
    Version   = "2012-10-17"
    Statement = [{ Effect = "Allow", Action = "sts:AssumeRole", Principal = { Service = "lambda.amazonaws.com" } }]
  })
  tags = { Name = "${local.prefix}-role-canary-${each.key}", service = "role" }
}

resource "aws_iam_role_policy" "canary" {
  for_each = var.canaries
  name     = "${local.prefix}-policy-canary-${each.key}"
  role     = aws_iam_role.canary[each.key].id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      { Sid = "Results", Effect = "Allow", Action = ["s3:PutObject"], Resource = "${local.bucket}/canary/${each.key}/*" },
      { Sid = "ResultBucket", Effect = "Allow", Action = ["s3:GetBucketLocation"], Resource = local.bucket },
      { Sid = "Keys", Effect = "Allow", Action = ["kms:Decrypt", "kms:GenerateDataKey"], Resource = var.results.key_arn, Condition = { StringEquals = { "kms:ViaService" = "s3.${var.scope.region}.amazonaws.com" } } },
      { Sid = "Logs", Effect = "Allow", Action = ["logs:CreateLogGroup", "logs:CreateLogStream", "logs:PutLogEvents"], Resource = "arn:aws:logs:${local.base}:log-group:/aws/lambda/cwsyn-${local.names[each.key]}-*" },
      { Sid = "Metrics", Effect = "Allow", Action = ["cloudwatch:PutMetricData"], Resource = "*", Condition = { StringEquals = { "cloudwatch:namespace" = "CloudWatchSynthetics" } } },
      { Sid = "NoBucketList", Effect = "Deny", Action = ["s3:ListAllMyBuckets"], Resource = "*" },
    ]
  })
}

resource "aws_synthetics_canary" "this" {
  for_each                 = var.canaries
  name                     = local.names[each.key]
  artifact_s3_location     = "s3://${var.results.bucket_name}/canary/${each.key}/"
  execution_role_arn       = aws_iam_role.canary[each.key].arn
  handler                  = "canary.handler"
  runtime_version          = var.runtime.version
  s3_bucket                = var.script.bucket_name
  s3_key                   = var.script.key
  s3_version               = var.script.version_id
  start_canary             = var.enabled
  delete_lambda            = true
  success_retention_period = 31
  failure_retention_period = 90
  artifact_config {
    s3_encryption {
      encryption_mode = "SSE_KMS"
      kms_key_arn     = var.results.key_arn
    }
  }
  schedule {
    expression = "rate(${each.value.minutes} minutes)"
  }
  run_config {
    timeout_in_seconds    = 60
    memory_in_mb          = 1024
    active_tracing        = false
    environment_variables = { CANARY_ENDPOINT = each.value.endpoint }
  }
  tags = { Name = local.names[each.key], service = "canary" }
}

# Two of three missed runs in a row, seen from outside. The alarm catalog groups it with the
# alarms of the entrance.
resource "aws_cloudwatch_metric_alarm" "failed" {
  for_each            = var.canaries
  alarm_name          = "${local.prefix}-alarm-canary-${each.key}"
  alarm_description   = "The endpoint ${each.key} does not answer from outside."
  namespace           = "CloudWatchSynthetics"
  metric_name         = "SuccessPercent"
  dimensions          = { CanaryName = local.names[each.key] }
  statistic           = "Average"
  period              = each.value.minutes * 60
  evaluation_periods  = 3
  datapoints_to_alarm = 2
  threshold           = 100
  comparison_operator = "LessThanThreshold"
  treat_missing_data  = "breaching"
  actions_enabled     = var.enabled
  alarm_actions       = [var.topic_arn]
  tags                = { Name = "${local.prefix}-alarm-canary-${each.key}", service = "alarm" }
}
