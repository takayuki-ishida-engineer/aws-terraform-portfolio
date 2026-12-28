# Vendor-neutral event integration adapter (pre-implementation, unverified).
#
# SNS topics -> SQS queue (DLQ) -> forwarder Lambda in private subnets -> HTTPS endpoint
# DynamoDB table: delivered (dedupe_key, status) with TTL, for duplicate suppression.
#
# Used for OPTIONAL bmc_helix (and any ITSM/AIOps webhook): the BMC event API, its
# authentication flow and payload schema could not be confirmed from a public source,
# so the endpoint, credential and payload mapping are inputs, not invented here.

locals {
  account  = var.expected_scope.account_id
  region   = var.expected_scope.region
  base     = "${var.name_prefix}-%s-${var.purpose}"
  function = format(local.base, "lambda")

  queue_sse = var.queue_kms_key_arn == null ? { sqs_managed_sse_enabled = true, kms_master_key_id = null } : { sqs_managed_sse_enabled = null, kms_master_key_id = var.queue_kms_key_arn }

  tags = merge(var.tags, { service = "lambda" })
}

check "alarm_topic_is_not_a_source" {
  assert {
    condition     = !contains(var.source_topic_arns, var.alarm_topic_arn)
    error_message = "alarm_topic_arn must not be one of source_topic_arns (the adapter would forward its own failures in a loop)."
  }
}

# --- Queue and DLQ -------------------------------------------------------------------

resource "aws_sqs_queue" "dlq" {
  name                      = "${format(local.base, "sqs")}-dlq"
  message_retention_seconds = 1209600 # 14 days for investigation and redrive
  # Helix processing DLQ baseline (DUET-11B4-012): explicit SQS default visibility and long polling.
  visibility_timeout_seconds = 30
  receive_wait_time_seconds  = var.helix_route != null ? 20 : 0
  sqs_managed_sse_enabled    = local.queue_sse.sqs_managed_sse_enabled
  kms_master_key_id          = local.queue_sse.kms_master_key_id
  tags                       = merge(local.tags, { Name = "${format(local.base, "sqs")}-dlq", service = "sqs" })
}

resource "aws_sqs_queue" "events" {
  name = format(local.base, "sqs")
  # 6x the 30 s Lambda timeout (AWS guidance for SQS event sources).
  visibility_timeout_seconds = var.helix_route != null ? 185 : 180
  message_retention_seconds  = 345600 # 4 days
  receive_wait_time_seconds  = 20
  sqs_managed_sse_enabled    = local.queue_sse.sqs_managed_sse_enabled
  kms_master_key_id          = local.queue_sse.kms_master_key_id
  redrive_policy = jsonencode({
    deadLetterTargetArn = aws_sqs_queue.dlq.arn
    maxReceiveCount     = var.max_receive_count
  })
  # The Helix events queue is never a dead-letter target (DUET-11B4-011).
  redrive_allow_policy = var.helix_route != null ? jsonencode({ redrivePermission = "denyAll" }) : null
  tags                 = merge(local.tags, { Name = format(local.base, "sqs"), service = "sqs" })
}

resource "aws_sqs_queue_redrive_allow_policy" "dlq" {
  queue_url = aws_sqs_queue.dlq.id
  redrive_allow_policy = jsonencode({
    redrivePermission = "byQueue"
    sourceQueueArns   = [aws_sqs_queue.events.arn]
  })
}

resource "aws_sqs_queue_policy" "events" {
  queue_url = aws_sqs_queue.events.id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = concat(var.helix_route == null ? [] : [{
      Sid       = "HelixDispatchOnly"
      Effect    = "Allow"
      Principal = { Service = "events.amazonaws.com" }
      Action    = "sqs:SendMessage"
      Resource  = aws_sqs_queue.events.arn
      Condition = { ArnEquals = { "aws:SourceArn" = var.helix_route.dispatch_rule_arn } }
      }], length(var.source_topic_arns) == 0 ? [] : [
      {
        Sid       = "SnsSourceTopicsOnly"
        Effect    = "Allow"
        Principal = { Service = "sns.amazonaws.com" }
        Action    = "sqs:SendMessage"
        Resource  = aws_sqs_queue.events.arn
        Condition = { ArnEquals = { "aws:SourceArn" = sort(tolist(var.source_topic_arns)) } }
      }], [
      {
        Sid       = "DenyInsecureTransport"
        Effect    = "Deny"
        Principal = "*"
        Action    = "sqs:*"
        Resource  = aws_sqs_queue.events.arn
        Condition = { Bool = { "aws:SecureTransport" = "false" } }
      },
    ])
  })
}

resource "aws_sqs_queue_policy" "dlq" {
  queue_url = aws_sqs_queue.dlq.id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Sid       = "DenyInsecureTransport"
      Effect    = "Deny"
      Principal = "*"
      Action    = "sqs:*"
      Resource  = aws_sqs_queue.dlq.arn
      Condition = { Bool = { "aws:SecureTransport" = "false" } }
    }]
  })
}

resource "aws_sns_topic_subscription" "events" {
  for_each  = var.source_topic_arns
  topic_arn = each.value
  protocol  = "sqs"
  endpoint  = aws_sqs_queue.events.arn
  # The SNS envelope is kept: the forwarder reads Message from it.
  raw_message_delivery = false
}

# --- Deduplication table -------------------------------------------------------------

resource "aws_dynamodb_table" "dedupe" {
  name         = format(local.base, "dynamodb")
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "dedupe_key"
  range_key    = "status"

  attribute {
    name = "dedupe_key"
    type = "S"
  }
  attribute {
    name = "status"
    type = "S"
  }

  ttl {
    attribute_name = "expires_at"
    enabled        = true
  }

  point_in_time_recovery {
    enabled = true
  }

  server_side_encryption {
    enabled     = var.table_kms_key_arn != null
    kms_key_arn = var.table_kms_key_arn
  }

  deletion_protection_enabled = var.expected_scope.environment != "dev" || var.helix_route != null

  tags = merge(local.tags, { Name = format(local.base, "dynamodb"), service = "dynamodb" })
}

# --- Network -------------------------------------------------------------------------

resource "aws_security_group" "forwarder" {
  name        = format(local.base, "sg")
  description = "Event forwarder: HTTPS egress only (destination narrowed by the Network Firewall allowlist)."
  vpc_id      = var.network.vpc_id
  tags        = merge(local.tags, { Name = format(local.base, "sg"), service = "sg" })
}

resource "aws_vpc_security_group_egress_rule" "https" {
  security_group_id = aws_security_group.forwarder.id
  description       = "HTTPS to the destination and AWS APIs (VPC endpoints or NAT plus firewall)"
  ip_protocol       = "tcp"
  from_port         = 443
  to_port           = 443
  cidr_ipv4         = "0.0.0.0/0"
  tags              = merge(local.tags, { Name = "${format(local.base, "sg")}-out-any-https", service = "sg" })
}

# --- Forwarder -----------------------------------------------------------------------

module "forwarder" {
  source                   = "../lambda_workload"
  permissions_boundary_arn = var.permissions_boundary_arn

  function_name     = local.function
  description       = "Vendor-neutral event forwarder (${var.purpose})."
  s3_bucket         = var.lambda_artifact.s3_bucket
  s3_key            = var.lambda_artifact.s3_key
  s3_object_version = var.lambda_artifact.s3_object_version
  runtime           = "python3.13"
  handler           = "forwarder.handler"
  log_format        = "JSON"
  architecture      = "arm64"
  memory_size       = 256
  timeout           = 30
  environment_variables = merge({
    DELIVERY_MODE        = var.destination.delivery_mode
    ENDPOINT_URL         = var.destination.endpoint_url
    ALLOWED_HOSTS        = join(",", sort(tolist(var.destination.allowed_hosts)))
    AUTH_HEADER_NAME     = var.destination.auth_header_name
    SECRET_ARN           = var.destination.secret_arn == null ? "" : var.destination.secret_arn
    SECRET_CACHE_SECONDS = "300"
    HTTP_TIMEOUT_SECONDS = tostring(var.http_timeout_seconds)
    DEDUPE_TABLE         = aws_dynamodb_table.dedupe.name
    DEDUPE_TTL_SECONDS   = tostring(var.dedupe_ttl_seconds)
    ENVIRONMENT          = var.expected_scope.environment
    METRIC_NAMESPACE     = "${var.name_prefix}/event-integration/${var.purpose}"
    MAPPING_JSON         = var.destination.mapping_json
    }, var.helix_route == null ? {} : {
    HELIX_ROUTE_JSON = jsonencode(merge(var.helix_route, {
      schema_version = 1, route_id = "helix", queue_arn = aws_sqs_queue.events.arn,
      scope          = merge(var.expected_scope, { project = trimsuffix(var.name_prefix, "-${var.expected_scope.environment}") }),
      origin         = "https://${one(var.destination.allowed_hosts)}", readback = var.destination.helix_readback
    }))
  })
  subnet_ids            = var.network.subnet_ids
  security_group_ids    = [aws_security_group.forwarder.id]
  enable_secret_read    = var.destination.secret_arn != null
  secret_arn            = var.destination.secret_arn
  secret_kms_key_arn    = var.destination.secret_kms_key_arn
  log_group_name        = "/aws/lambda/${local.function}"
  log_retention_in_days = var.log_retention_in_days
  log_kms_key_arn       = var.log_kms_key_arn
  policy_name           = format(local.base, "policy-lambda")
  role_name             = format(local.base, "role-lambda")
  partition             = var.expected_scope.partition
  account_id            = local.account
  region                = local.region
  tags                  = local.tags
}

# Workload permissions beside lambda_workload's logging policy: queue consumption,
# the deduplication table and VPC ENI management limited to this function's subnets
# and security group (equivalent to AWSLambdaVPCAccessExecutionRole, narrowed).
resource "aws_iam_role_policy" "forwarder" {
  name = format(local.base, "policy")
  role = module.forwarder.execution_role_name
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = concat(var.helix_route == null ? [] : [{
      Sid       = "ReadHelixVisibilityCredential", Effect = "Allow", Action = "secretsmanager:GetSecretValue",
      Resource  = var.destination.helix_readback.secret_arn,
      Condition = { StringEquals = { "secretsmanager:VersionStage" = "AWSCURRENT" } }
      }], try(var.destination.helix_readback.secret_kms_key_arn, null) == null ? [] : [{
      Sid      = "DecryptHelixVisibilityCredential", Effect = "Allow", Action = "kms:Decrypt",
      Resource = var.destination.helix_readback.secret_kms_key_arn,
      Condition = { StringEquals = { "kms:ViaService" = "secretsmanager.ca-central-1.amazonaws.com",
      "kms:EncryptionContext:SecretARN" = var.destination.helix_readback.secret_arn } }
      }], [
      {
        Sid      = "ConsumeQueue"
        Effect   = "Allow"
        Action   = ["sqs:ReceiveMessage", "sqs:DeleteMessage", "sqs:GetQueueAttributes", "sqs:ChangeMessageVisibility"]
        Resource = aws_sqs_queue.events.arn
      },
      {
        Sid      = "DedupeTable"
        Effect   = "Allow"
        Action   = ["dynamodb:GetItem", "dynamodb:PutItem"]
        Resource = aws_dynamodb_table.dedupe.arn
      },
      {
        Sid      = "DescribeEni"
        Effect   = "Allow"
        Action   = ["ec2:DescribeNetworkInterfaces", "ec2:DescribeSubnets", "ec2:DescribeSecurityGroups", "ec2:DescribeVpcs"]
        Resource = "*"
      },
      {
        Sid    = "CreateEniInOwnSubnets"
        Effect = "Allow"
        Action = "ec2:CreateNetworkInterface"
        Resource = concat(
          [for id in var.network.subnet_ids : "arn:aws:ec2:${local.region}:${local.account}:subnet/${id}"],
          [aws_security_group.forwarder.arn, "arn:aws:ec2:${local.region}:${local.account}:network-interface/*"],
        )
      },
      {
        Sid      = "ManageOwnEni"
        Effect   = "Allow"
        Action   = ["ec2:DeleteNetworkInterface", "ec2:AssignPrivateIpAddresses", "ec2:UnassignPrivateIpAddresses"]
        Resource = "arn:aws:ec2:${local.region}:${local.account}:network-interface/*"
      },
      ], var.queue_kms_key_arn == null ? [] : [{
        Sid      = "DecryptQueue"
        Effect   = "Allow"
        Action   = "kms:Decrypt"
        Resource = var.queue_kms_key_arn
        }], var.table_kms_key_arn == null ? [] : [{
        Sid      = "TableKey"
        Effect   = "Allow"
        Action   = ["kms:Decrypt", "kms:GenerateDataKey"]
        Resource = var.table_kms_key_arn
    }])
  })
}

resource "aws_lambda_event_source_mapping" "events" {
  enabled                            = var.destination.delivery_mode == "bmc_helix_v2" ? false : null
  event_source_arn                   = aws_sqs_queue.events.arn
  function_name                      = module.forwarder.function_arn
  batch_size                         = 10
  maximum_batching_window_in_seconds = 5
  function_response_types            = ["ReportBatchItemFailures"]
  scaling_config {
    # Bounded fan-out towards a vendor API with rate limits.
    maximum_concurrency = 2
  }
  depends_on = [aws_iam_role_policy.forwarder]
}

# --- Alarms --------------------------------------------------------------------------

locals {
  alarms = {
    dlq = {
      description = "Events reached the DLQ: delivery failed after every retry."
      namespace   = "AWS/SQS"
      metric      = "ApproximateNumberOfMessagesVisible"
      statistic   = "Maximum"
      threshold   = 0
      dimensions  = tomap({ QueueName = aws_sqs_queue.dlq.name })
    }
    backlog = {
      description = "Oldest event older than 15 minutes: the destination is down or throttling."
      namespace   = "AWS/SQS"
      metric      = "ApproximateAgeOfOldestMessage"
      statistic   = "Maximum"
      threshold   = 900
      dimensions  = tomap({ QueueName = aws_sqs_queue.events.name })
    }
    errors = {
      description = "Forwarder invocation errors."
      namespace   = "AWS/Lambda"
      metric      = "Errors"
      statistic   = "Sum"
      threshold   = 0
      dimensions  = tomap({ FunctionName = local.function })
    }
    permanent = {
      description = "Deliveries rejected by the destination (mapping, auth or request errors)."
      namespace   = "${var.name_prefix}/event-integration/${var.purpose}"
      metric      = "PermanentFailure"
      statistic   = "Sum"
      threshold   = 0
      dimensions  = tomap({})
    }
  }
}

resource "aws_cloudwatch_metric_alarm" "this" {
  for_each            = local.alarms
  alarm_name          = "${format(local.base, "alarm")}-${each.key}"
  alarm_description   = each.value.description
  namespace           = each.value.namespace
  metric_name         = each.value.metric
  statistic           = each.value.statistic
  period              = 300
  evaluation_periods  = 1
  threshold           = each.value.threshold
  comparison_operator = "GreaterThanThreshold"
  dimensions          = each.value.dimensions
  treat_missing_data  = "notBreaching"
  alarm_actions       = [var.alarm_topic_arn]
  ok_actions          = [var.alarm_topic_arn]
  tags                = merge(local.tags, { Name = "${format(local.base, "alarm")}-${each.key}", service = "alarm" })
}
