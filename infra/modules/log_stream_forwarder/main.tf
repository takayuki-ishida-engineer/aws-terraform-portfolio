# Pre-implementation (local branch asset): Technology Selection SIEM / Log Analytics
# forwarder. CloudWatch Logs subscription filters -> Amazon Data Firehose -> the
# selected external destination, with failed records backed up to S3.
#
#   destination = "splunk"        splunk_configuration (HEC), token from Secrets Manager
#   destination = "http_endpoint" http_endpoint_configuration (New Relic metrics, Datadog and other
#                                 Firehose HTTP endpoint partners), key from Secrets Manager
#   destination = "opensearchserverless"
#                                 opensearchserverless_configuration with vpc_config to a
#                                 TIMESERIES collection (opensearch_serverless_collection,
#                                 purpose logs); IAM authentication, no secret
#
# Secrets Manager approach A: the secret metadata exists elsewhere (secrets_manager
# module) and its value is registered outside Terraform. Firehose reads it at run time
# through secrets_manager_configuration; no token or key passes through Terraform.
# Sumo Logic is intentionally not supported: its Firehose endpoint carries the token
# in the URL, which would place a secret in configuration and State.
#
# Evidence (read 2026-12-11): Terraform aws_kinesis_firehose_delivery_stream
# (splunk_configuration, http_endpoint_configuration, secrets_manager_configuration,
# processing_configuration, server_side_encryption); Amazon Data Firehose developer guide
# "Authenticate with AWS Secrets Manager", "Decompress CloudWatch Logs", and
# "Send CloudWatch Logs to Firehose" (subscription filter role trust/permissions).

locals {
  backup_prefix = var.purpose == "nr-metrics" ? "${var.name_prefix}/nr-metrics" : var.purpose
  secret_key_arn = var.destination_secret_arn == null || local.to_aoss ? null : (
    var.destination_secret_kms_key_arn != null ? var.destination_secret_kms_key_arn :
    (var.purpose == "nr-metrics" ? null : var.kms_key_arn)
  )
  stream_name = "${var.name_prefix}-firehose-${var.purpose}"
  names = {
    firehose_role   = "${var.name_prefix}-role-firehose-${var.purpose}"
    firehose_policy = "${var.name_prefix}-policy-firehose-${var.purpose}"
    logs_role       = "${var.name_prefix}-role-cwl-${var.purpose}"
    logs_policy     = "${var.name_prefix}-policy-cwl-${var.purpose}"
    log_group       = "/aws/kinesisfirehose/${var.name_prefix}-firehose-${var.purpose}"
  }
  account   = var.expected_scope.account_id
  region    = var.expected_scope.region
  partition = "aws"

  stream_arn = "arn:${local.partition}:firehose:${local.region}:${local.account}:deliverystream/${local.stream_name}"
  to_aoss    = var.destination == "opensearchserverless"

  # Built-in processors for CloudWatch Logs payloads (gzip, subscription envelope).
  processors = var.decompress_cloudwatch_logs ? [
    { type = "Decompression", parameters = [{ name = "CompressionFormat", value = "GZIP" }] },
    { type = "CloudWatchLogProcessing", parameters = [{ name = "DataMessageExtraction", value = "true" }] },
  ] : []
}

# ------------------------------------------------------------------ delivery logging

resource "aws_cloudwatch_log_group" "firehose" {
  name              = local.names.log_group
  retention_in_days = var.log_retention_days
  kms_key_id        = var.kms_key_arn
  tags              = merge(var.tags, { Name = local.names.log_group, service = "firehose" })
}

resource "aws_cloudwatch_log_stream" "destination" {
  name           = "DestinationDelivery"
  log_group_name = aws_cloudwatch_log_group.firehose.name
}

resource "aws_cloudwatch_log_stream" "backup" {
  name           = "BackupDelivery"
  log_group_name = aws_cloudwatch_log_group.firehose.name
}

# ------------------------------------------------------------------- Firehose role

resource "aws_iam_role" "firehose" {
  name                 = local.names.firehose_role
  permissions_boundary = var.permissions_boundary_arn
  assume_role_policy = jsonencode({ Version = "2012-10-17", Statement = [{
    Effect    = "Allow"
    Principal = { Service = "firehose.amazonaws.com" }
    Action    = "sts:AssumeRole"
    Condition = { StringEquals = { "sts:ExternalId" = local.account } }
  }] })
  tags = merge(var.tags, { Name = local.names.firehose_role, service = "role" })
}

resource "aws_iam_role_policy" "firehose" {
  name = local.names.firehose_policy
  role = aws_iam_role.firehose.name
  policy = jsonencode({ Version = "2012-10-17", Statement = concat([
    {
      Sid      = "BackupBucket"
      Effect   = "Allow"
      Action   = ["s3:GetBucketLocation", "s3:ListBucket", "s3:ListBucketMultipartUploads"]
      Resource = var.backup_bucket_arn
    },
    {
      Sid    = "BackupObjects"
      Effect = "Allow"
      Action = ["s3:AbortMultipartUpload", "s3:GetObject", "s3:PutObject"]
      Resource = [
        "${var.backup_bucket_arn}/${local.backup_prefix}/failed/*",
        "${var.backup_bucket_arn}/${local.backup_prefix}/error/*",
      ]
    },
    {
      Sid      = "DeliveryLogging"
      Effect   = "Allow"
      Action   = ["logs:PutLogEvents"]
      Resource = ["${aws_cloudwatch_log_group.firehose.arn}:log-stream:*"]
    },
    {
      Sid      = "FailureStorageEncryption"
      Effect   = "Allow"
      Action   = ["kms:Decrypt", "kms:GenerateDataKey"]
      Resource = var.kms_key_arn
      Condition = {
        StringEquals = { "kms:ViaService" = "s3.${local.region}.amazonaws.com" }
        StringLike = {
          "kms:EncryptionContext:aws:s3:arn" = [
            var.backup_bucket_arn,
            "${var.backup_bucket_arn}/${local.backup_prefix}/failed/*",
            "${var.backup_bucket_arn}/${local.backup_prefix}/error/*",
          ]
        }
      }
    },
    {
      Sid       = "FirehoseStreamEncryption"
      Effect    = "Allow"
      Action    = ["kms:Decrypt", "kms:GenerateDataKey"]
      Resource  = var.kms_key_arn
      Condition = { StringEquals = { "kms:ViaService" = "firehose.${local.region}.amazonaws.com" } }
    },
    {
      Sid      = "DeliveryLogEncryption"
      Effect   = "Allow"
      Action   = ["kms:Encrypt", "kms:Decrypt", "kms:ReEncrypt*", "kms:GenerateDataKey*"]
      Resource = var.kms_key_arn
      Condition = {
        StringEquals = { "kms:ViaService" = "logs.${local.region}.amazonaws.com" }
        ArnEquals    = { "kms:EncryptionContext:aws:logs:arn" = "arn:aws:logs:${local.region}:${local.account}:log-group:${local.names.log_group}" }
      }
    },
    {
      Sid       = "DescribeDeliveryLogKey"
      Effect    = "Allow"
      Action    = ["kms:DescribeKey"]
      Resource  = var.kms_key_arn
      Condition = { StringEquals = { "kms:ViaService" = "logs.${local.region}.amazonaws.com" } }
    },
    ], local.secret_key_arn == null ? [] : [{
      Sid      = "DecryptDestinationSecret"
      Effect   = "Allow"
      Action   = ["kms:Decrypt"]
      Resource = local.secret_key_arn
      Condition = { StringEquals = {
        "kms:ViaService"                  = "secretsmanager.${local.region}.amazonaws.com"
        "kms:EncryptionContext:SecretARN" = var.destination_secret_arn
      } }
      }], var.destination_secret_arn == null ? [] : [{
      Sid      = "ReadDestinationSecret"
      Effect   = "Allow"
      Action   = ["secretsmanager:GetSecretValue"]
      Resource = var.destination_secret_arn
      }], local.to_aoss && var.opensearch_serverless != null ? [{
      # The collection's data access policy limits the indexes and operations further.
      Sid      = "OpenSearchServerlessApi"
      Effect   = "Allow"
      Action   = ["aoss:APIAccessAll"]
      Resource = var.opensearch_serverless.collection_arn
      }] : [], local.to_aoss && var.opensearch_serverless != null ? [{
      # Firehose VPC delivery: Firehose creates and removes its network interfaces in the
      # listed subnets (Firehose developer guide, access control for VPC destinations).
      # The describe calls do not support resource-level scoping.
      Sid    = "VpcDeliveryInterfaces"
      Effect = "Allow"
      Action = ["ec2:DescribeVpcs", "ec2:DescribeVpcAttribute", "ec2:DescribeSubnets", "ec2:DescribeSecurityGroups", "ec2:DescribeNetworkInterfaces",
      "ec2:CreateNetworkInterface", "ec2:CreateNetworkInterfacePermission", "ec2:DeleteNetworkInterface"]
      Resource  = "*"
      Condition = { StringEquals = { "aws:RequestedRegion" = local.region } }
  }] : []) })
}

# --------------------------------------------------------------- delivery stream

resource "aws_kinesis_firehose_delivery_stream" "this" {
  name        = local.stream_name
  destination = var.destination

  server_side_encryption {
    enabled  = true
    key_type = "CUSTOMER_MANAGED_CMK"
    key_arn  = var.kms_key_arn
  }

  dynamic "splunk_configuration" {
    for_each = var.destination == "splunk" && var.splunk != null ? [var.splunk] : []
    content {
      hec_endpoint               = splunk_configuration.value.hec_endpoint
      hec_endpoint_type          = splunk_configuration.value.hec_endpoint_type
      hec_acknowledgment_timeout = splunk_configuration.value.hec_acknowledgment_timeout
      retry_duration             = var.retry_duration_seconds
      s3_backup_mode             = "FailedEventsOnly"

      secrets_manager_configuration {
        enabled    = true
        secret_arn = var.destination_secret_arn
        role_arn   = aws_iam_role.firehose.arn
      }

      s3_configuration {
        role_arn            = aws_iam_role.firehose.arn
        bucket_arn          = var.backup_bucket_arn
        prefix              = "${local.backup_prefix}/failed/"
        error_output_prefix = "${local.backup_prefix}/error/!{firehose:error-output-type}/"
        compression_format  = "GZIP"
        kms_key_arn         = var.kms_key_arn
        cloudwatch_logging_options {
          enabled         = true
          log_group_name  = aws_cloudwatch_log_group.firehose.name
          log_stream_name = aws_cloudwatch_log_stream.backup.name
        }
      }

      dynamic "processing_configuration" {
        for_each = length(local.processors) > 0 ? [1] : []
        content {
          enabled = true
          dynamic "processors" {
            for_each = local.processors
            content {
              type = processors.value.type
              dynamic "parameters" {
                for_each = processors.value.parameters
                content {
                  parameter_name  = parameters.value.name
                  parameter_value = parameters.value.value
                }
              }
            }
          }
        }
      }

      cloudwatch_logging_options {
        enabled         = true
        log_group_name  = aws_cloudwatch_log_group.firehose.name
        log_stream_name = aws_cloudwatch_log_stream.destination.name
      }
    }
  }

  dynamic "http_endpoint_configuration" {
    for_each = var.destination == "http_endpoint" && var.http_endpoint != null ? [var.http_endpoint] : []
    content {
      url                = http_endpoint_configuration.value.url
      name               = http_endpoint_configuration.value.name
      role_arn           = aws_iam_role.firehose.arn
      retry_duration     = var.retry_duration_seconds
      buffering_size     = http_endpoint_configuration.value.buffering_size_mib
      buffering_interval = http_endpoint_configuration.value.buffering_interval_seconds
      s3_backup_mode     = "FailedDataOnly"

      secrets_manager_configuration {
        enabled    = true
        secret_arn = var.destination_secret_arn
        role_arn   = aws_iam_role.firehose.arn
      }

      request_configuration {
        content_encoding = "GZIP"
        dynamic "common_attributes" {
          for_each = http_endpoint_configuration.value.common_attributes
          content {
            name  = common_attributes.key
            value = common_attributes.value
          }
        }
      }

      s3_configuration {
        role_arn            = aws_iam_role.firehose.arn
        bucket_arn          = var.backup_bucket_arn
        prefix              = "${local.backup_prefix}/failed/"
        error_output_prefix = "${local.backup_prefix}/error/!{firehose:error-output-type}/"
        compression_format  = "GZIP"
        kms_key_arn         = var.kms_key_arn
        cloudwatch_logging_options {
          enabled         = true
          log_group_name  = aws_cloudwatch_log_group.firehose.name
          log_stream_name = aws_cloudwatch_log_stream.backup.name
        }
      }

      dynamic "processing_configuration" {
        for_each = length(local.processors) > 0 ? [1] : []
        content {
          enabled = true
          dynamic "processors" {
            for_each = local.processors
            content {
              type = processors.value.type
              dynamic "parameters" {
                for_each = processors.value.parameters
                content {
                  parameter_name  = parameters.value.name
                  parameter_value = parameters.value.value
                }
              }
            }
          }
        }
      }

      cloudwatch_logging_options {
        enabled         = true
        log_group_name  = aws_cloudwatch_log_group.firehose.name
        log_stream_name = aws_cloudwatch_log_stream.destination.name
      }
    }
  }

  dynamic "opensearchserverless_configuration" {
    for_each = local.to_aoss && var.opensearch_serverless != null ? [var.opensearch_serverless] : []
    content {
      collection_endpoint = opensearchserverless_configuration.value.collection_endpoint
      index_name          = opensearchserverless_configuration.value.index_name
      role_arn            = aws_iam_role.firehose.arn
      retry_duration      = var.retry_duration_seconds
      buffering_size      = opensearchserverless_configuration.value.buffering_size_mib
      buffering_interval  = opensearchserverless_configuration.value.buffering_interval_seconds
      s3_backup_mode      = "FailedDocumentsOnly"

      vpc_config {
        role_arn           = aws_iam_role.firehose.arn
        subnet_ids         = sort(tolist(opensearchserverless_configuration.value.subnet_ids))
        security_group_ids = sort(tolist(opensearchserverless_configuration.value.security_group_ids))
      }

      s3_configuration {
        role_arn            = aws_iam_role.firehose.arn
        bucket_arn          = var.backup_bucket_arn
        prefix              = "${local.backup_prefix}/failed/"
        error_output_prefix = "${local.backup_prefix}/error/!{firehose:error-output-type}/"
        compression_format  = "GZIP"
        kms_key_arn         = var.kms_key_arn
        cloudwatch_logging_options {
          enabled         = true
          log_group_name  = aws_cloudwatch_log_group.firehose.name
          log_stream_name = aws_cloudwatch_log_stream.backup.name
        }
      }

      dynamic "processing_configuration" {
        for_each = length(local.processors) > 0 ? [1] : []
        content {
          enabled = true
          dynamic "processors" {
            for_each = local.processors
            content {
              type = processors.value.type
              dynamic "parameters" {
                for_each = processors.value.parameters
                content {
                  parameter_name  = parameters.value.name
                  parameter_value = parameters.value.value
                }
              }
            }
          }
        }
      }

      cloudwatch_logging_options {
        enabled         = true
        log_group_name  = aws_cloudwatch_log_group.firehose.name
        log_stream_name = aws_cloudwatch_log_stream.destination.name
      }
    }
  }

  tags = merge(var.tags, { Name = local.stream_name, service = "firehose" })

  depends_on = [aws_iam_role_policy.firehose]

  lifecycle {
    precondition {
      condition     = var.backup_bucket_arn == "arn:aws:s3:::${var.name_prefix}-s3-delivery-failures"
      error_message = "Firehose requires the dedicated delivery-failures bucket for this scope."
    }
    precondition {
      condition = var.purpose != "nr-metrics" ? true : try(
        var.destination == "http_endpoint" && var.splunk == null && var.opensearch_serverless == null &&
        var.http_endpoint != null && var.destination_secret_arn != null &&
        !var.decompress_cloudwatch_logs && length(var.log_group_subscriptions) == 0 &&
        length(var.http_endpoint.common_attributes) == 0 &&
        var.http_endpoint.name == "${var.name_prefix}-newrelic-metrics" &&
        contains([
          "https://aws-api.newrelic.com/cloudwatch-metrics/v1",
          "https://aws-api.eu01.nr-data.net/cloudwatch-metrics/v1",
        ], var.http_endpoint.url) &&
        var.retry_duration_seconds == 60 && var.http_endpoint.buffering_size_mib == 1 &&
        var.http_endpoint.buffering_interval_seconds == 60, false
      )
      error_message = "nr-metrics requires dedicated New Relic HTTP delivery with a runtime secret, 1 MiB/60 s buffering, 60 s retry and no log processing, subscriptions or attributes."
    }
    precondition {
      condition     = (var.destination == "splunk") == (var.splunk != null) && (var.destination == "http_endpoint") == (var.http_endpoint != null) && local.to_aoss == (var.opensearch_serverless != null)
      error_message = "Provide exactly the configuration object that matches destination (splunk, http_endpoint or opensearch_serverless)."
    }
    precondition {
      condition     = local.to_aoss == (var.destination_secret_arn == null)
      error_message = "destination_secret_arn is required for splunk and http_endpoint and must be null for opensearchserverless."
    }
  }
}

# ------------------------------------------------- CloudWatch Logs subscription sources

resource "aws_iam_role" "logs" {
  count                = length(var.log_group_subscriptions) > 0 ? 1 : 0
  name                 = local.names.logs_role
  permissions_boundary = var.permissions_boundary_arn
  assume_role_policy = jsonencode({ Version = "2012-10-17", Statement = [{
    Effect    = "Allow"
    Principal = { Service = "logs.amazonaws.com" }
    Action    = "sts:AssumeRole"
    Condition = { StringLike = { "aws:SourceArn" = "arn:${local.partition}:logs:${local.region}:${local.account}:*" } }
  }] })
  tags = merge(var.tags, { Name = local.names.logs_role, service = "role" })
}

resource "aws_iam_role_policy" "logs" {
  count = length(var.log_group_subscriptions) > 0 ? 1 : 0
  name  = local.names.logs_policy
  role  = aws_iam_role.logs[0].name
  policy = jsonencode({ Version = "2012-10-17", Statement = [{
    Sid      = "PutToSelectedStream"
    Effect   = "Allow"
    Action   = ["firehose:PutRecord", "firehose:PutRecordBatch"]
    Resource = local.stream_arn
    }, {
    Sid       = "FirehoseStreamEncryption"
    Effect    = "Allow"
    Action    = ["kms:GenerateDataKey", "kms:Decrypt"]
    Resource  = var.kms_key_arn
    Condition = { StringEquals = { "kms:ViaService" = "firehose.${local.region}.amazonaws.com" } }
  }] })
}

resource "aws_cloudwatch_log_subscription_filter" "source" {
  for_each        = var.log_group_subscriptions
  name            = "${var.name_prefix}-subscription-${var.purpose}-${each.key}"
  log_group_name  = each.value.log_group_name
  filter_pattern  = each.value.filter_pattern
  destination_arn = aws_kinesis_firehose_delivery_stream.this.arn
  role_arn        = aws_iam_role.logs[0].arn
  depends_on      = [aws_iam_role_policy.logs]
}
