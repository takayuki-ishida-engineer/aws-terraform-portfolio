locals {
  endpoint_by_region = {
    US = "https://aws-api.newrelic.com/cloudwatch-metrics/v1"
    EU = "https://aws-api.eu01.nr-data.net/cloudwatch-metrics/v1"
  }
  stream_name = "${var.name_prefix}-nr-metric-stream"
  role_name   = "${var.name_prefix}-role-nr-metric-stream"
}

module "delivery" {
  source = "../log_stream_forwarder"

  name_prefix    = var.name_prefix
  expected_scope = var.expected_scope
  purpose        = "nr-metrics"
  destination    = "http_endpoint"
  http_endpoint = {
    name                       = "${var.name_prefix}-newrelic-metrics"
    url                        = local.endpoint_by_region[var.newrelic_region]
    buffering_size_mib         = 1
    buffering_interval_seconds = 60
    common_attributes          = {}
  }
  destination_secret_arn         = var.license_secret_arn
  destination_secret_kms_key_arn = var.license_secret_kms_key_arn
  backup_bucket_arn              = var.backup_bucket_arn
  kms_key_arn                    = var.kms_key_arn
  decompress_cloudwatch_logs     = false
  retry_duration_seconds         = 60
  log_group_subscriptions        = {}
  tags                           = var.tags
}

resource "aws_iam_role" "metric_stream" {
  name = local.role_name
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect    = "Allow"
      Principal = { Service = "streams.metrics.cloudwatch.amazonaws.com" }
      Action    = "sts:AssumeRole"
    }]
  })
  tags = merge(var.tags, { Name = local.role_name, service = "role" })
}

resource "aws_iam_role_policy" "metric_stream" {
  name = "${var.name_prefix}-policy-nr-metric-stream"
  role = aws_iam_role.metric_stream.name
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect   = "Allow"
      Action   = ["firehose:PutRecord", "firehose:PutRecordBatch"]
      Resource = module.delivery.delivery_stream_arn
      }, {
      Sid       = "FirehoseStreamEncryption"
      Effect    = "Allow"
      Action    = ["kms:GenerateDataKey", "kms:Decrypt"]
      Resource  = var.kms_key_arn
      Condition = { StringEquals = { "kms:ViaService" = "firehose.${var.expected_scope.region}.amazonaws.com" } }
    }]
  })
}

resource "aws_cloudwatch_metric_stream" "this" {
  region                          = var.expected_scope.region
  name                            = local.stream_name
  role_arn                        = aws_iam_role.metric_stream.arn
  firehose_arn                    = module.delivery.delivery_stream_arn
  output_format                   = "opentelemetry1.0"
  include_linked_accounts_metrics = false

  dynamic "include_filter" {
    for_each = var.include_filters
    content {
      namespace    = include_filter.key
      metric_names = length(include_filter.value) == 0 ? null : sort(tolist(include_filter.value))
    }
  }

  tags       = merge(var.tags, { Name = local.stream_name, service = "cloudwatch" })
  depends_on = [aws_iam_role_policy.metric_stream]
}
