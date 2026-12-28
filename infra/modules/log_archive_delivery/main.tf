# Raw archive of application logs: CloudWatch Logs -> Firehose -> bucket data-raw. One stream
# only for logs; streams from MSK are separate.
#
# The records stay as CloudWatch Logs sends them: gzip with the envelope (owner, log group,
# log stream, filter). Firehose therefore neither decompresses nor extracts messages, because
# DataMessageExtraction would throw the origin of a line away. ops/log_archive/read_archive.py
# reads the objects and refuses a record without an origin.
#
# Loop protection: the log group of the stream itself and the groups of functions that react
# to these logs cannot be archived here.
#
# Cost factors: archived volume twice (CloudWatch Logs and S3), Firehose per GB.
#
# Evidence: CloudWatch Logs User Guide "Subscription filters with Amazon Data Firehose",
# Firehose Developer Guide "Decompress CloudWatch Logs", "Controlling access".

locals {
  prefix  = "${var.scope.project}-${var.scope.environment}"
  base    = "${var.scope.region}:${var.scope.account_id}"
  name    = "${local.prefix}-firehose-logs-raw"
  stream  = "arn:aws:firehose:${local.base}:deliverystream/${local.name}"
  own_log = "/aws/kinesisfirehose/${local.name}"
  bucket  = "arn:aws:s3:::${var.archive.bucket_name}"
}

resource "aws_cloudwatch_log_group" "delivery" {
  name              = local.own_log
  retention_in_days = 90
  kms_key_id        = var.logs_key_arn
  tags              = { Name = local.own_log, service = "logs" }
}

resource "aws_cloudwatch_log_stream" "delivery" {
  name           = "S3Delivery"
  log_group_name = aws_cloudwatch_log_group.delivery.name
}

resource "aws_iam_role" "delivery" {
  name                 = "${local.prefix}-role-logs-raw"
  max_session_duration = 3600
  permissions_boundary = var.permissions_boundary_arn
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect    = "Allow"
      Action    = "sts:AssumeRole"
      Principal = { Service = "firehose.amazonaws.com" }
      Condition = { StringEquals = { "aws:SourceAccount" = var.scope.account_id }, ArnEquals = { "aws:SourceArn" = local.stream } }
    }]
  })
  tags = { Name = "${local.prefix}-role-logs-raw", service = "role" }
}

resource "aws_iam_role_policy" "delivery" {
  name = "${local.prefix}-policy-logs-raw"
  role = aws_iam_role.delivery.id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      { Sid = "WriteObjects", Effect = "Allow", Action = ["s3:AbortMultipartUpload", "s3:GetObject", "s3:PutObject"], Resource = "${local.bucket}/${var.archive.prefix}*" },
      { Sid = "Bucket", Effect = "Allow", Action = ["s3:GetBucketLocation", "s3:ListBucket", "s3:ListBucketMultipartUploads"], Resource = local.bucket },
      { Sid = "Key", Effect = "Allow", Action = ["kms:Decrypt", "kms:GenerateDataKey"], Resource = var.archive.key_arn, Condition = { StringEquals = { "kms:ViaService" = "s3.${var.scope.region}.amazonaws.com" }, StringLike = { "kms:EncryptionContext:aws:s3:arn" = [local.bucket, "${local.bucket}/*"] } } },
      { Sid = "Errors", Effect = "Allow", Action = ["logs:PutLogEvents"], Resource = "arn:aws:logs:${local.base}:log-group:${local.own_log}:log-stream:S3Delivery" },
    ]
  })
}

resource "aws_kinesis_firehose_delivery_stream" "logs" {
  name        = local.name
  destination = "extended_s3"
  server_side_encryption {
    enabled  = true
    key_type = "CUSTOMER_MANAGED_CMK"
    key_arn  = var.archive.key_arn
  }
  extended_s3_configuration {
    bucket_arn          = local.bucket
    role_arn            = aws_iam_role.delivery.arn
    kms_key_arn         = var.archive.key_arn
    prefix              = "${var.archive.prefix}!{timestamp:yyyy/MM/dd/HH}/"
    error_output_prefix = "${var.archive.prefix}failed/!{firehose:error-output-type}/!{timestamp:yyyy/MM/dd}/"
    file_extension      = ".gz"
    compression_format  = "UNCOMPRESSED" # the records are gzip already
    buffering_size      = 16
    buffering_interval  = 300
    cloudwatch_logging_options {
      enabled         = true
      log_group_name  = aws_cloudwatch_log_group.delivery.name
      log_stream_name = aws_cloudwatch_log_stream.delivery.name
    }
  }
  tags       = { Name = local.name, service = "firehose" }
  depends_on = [aws_iam_role_policy.delivery]
}

resource "aws_iam_role" "subscription" {
  name                 = "${local.prefix}-role-logs-subscription"
  max_session_duration = 3600
  permissions_boundary = var.permissions_boundary_arn
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect    = "Allow"
      Action    = "sts:AssumeRole"
      Principal = { Service = "logs.amazonaws.com" }
      Condition = { StringLike = { "aws:SourceArn" = "arn:aws:logs:${local.base}:*" } }
    }]
  })
  tags = { Name = "${local.prefix}-role-logs-subscription", service = "role" }
}

resource "aws_iam_role_policy" "subscription" {
  name = "${local.prefix}-policy-logs-subscription"
  role = aws_iam_role.subscription.id
  policy = jsonencode({
    Version   = "2012-10-17"
    Statement = [{ Sid = "OneStream", Effect = "Allow", Action = ["firehose:PutRecord", "firehose:PutRecordBatch"], Resource = local.stream }]
  })
}

resource "aws_cloudwatch_log_subscription_filter" "this" {
  for_each        = var.enabled ? var.log_groups : {}
  name            = "${local.prefix}-subscription-raw-${each.key}"
  log_group_name  = each.value
  filter_pattern  = ""
  destination_arn = aws_kinesis_firehose_delivery_stream.logs.arn
  role_arn        = aws_iam_role.subscription.arn
  distribution    = "ByLogStream"
  depends_on      = [aws_iam_role_policy.subscription]
}

# Late means that Firehose keeps trying. After 24 hours it writes the records below failed/ or loses them.
resource "aws_cloudwatch_metric_alarm" "late" {
  for_each = {
    fresh   = { metric = "DeliveryToS3.DataFreshness", statistic = "Maximum", limit = 3600, below = false, text = "The oldest log record waits for more than one hour. After 24 hours Firehose stops trying." }
    success = { metric = "DeliveryToS3.Success", statistic = "Average", limit = 1, below = true, text = "Firehose could not write every object. Read the delivery log and the prefix failed/." }
  }
  alarm_name          = "${local.prefix}-alarm-logs-raw-${each.key}"
  alarm_description   = each.value.text
  namespace           = "AWS/Firehose"
  metric_name         = each.value.metric
  dimensions          = { DeliveryStreamName = local.name }
  statistic           = each.value.statistic
  period              = 300
  evaluation_periods  = 3
  datapoints_to_alarm = 2
  threshold           = each.value.limit
  comparison_operator = each.value.below ? "LessThanThreshold" : "GreaterThanThreshold"
  treat_missing_data  = "notBreaching"
  actions_enabled     = var.enabled
  alarm_actions       = [var.topic_arn]
  tags                = { Name = "${local.prefix}-alarm-logs-raw-${each.key}", service = "alarm" }
}
