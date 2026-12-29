# Independent request sender and registrar are external. No initial state, starts, trust grants or public endpoint.
variable "origin_control" {
  type = object({
    target            = string
    boundary_arn      = string
    sender_key        = string
    sender_table_arn  = string
    bucket            = string
    object_key        = string
    object_version    = string
    code_hash         = string
    administrator_arn = string
  })
  default = null
  validation {
    condition = var.origin_control == null ? true : try(
      var.scope.environment == "prod" && !var.enabled &&
      startswith(var.origin_control.sender_table_arn, "arn:aws:dynamodb:${var.scope.region}:${var.scope.account_id}:table/") &&
      startswith(var.origin_control.sender_key, "arn:aws:kms:${var.scope.region}:${var.scope.account_id}:key/") &&
      startswith(var.origin_control.administrator_arn, "arn:aws:iam::${var.scope.account_id}:role/") &&
    startswith(var.origin_control.boundary_arn, "arn:aws:iam::${var.scope.account_id}:policy/"), false)
    error_message = "The authority, sender and boundary must be scoped to this production account."
  }
}

locals {
  oc       = var.origin_control
  oc_lanes = local.oc == null ? toset([]) : toset(["A", "B"])
  oc_jobs = local.oc == null ? tomap({}) : tomap({
    intake   = { handler = "intake.handler", reserve = 2, lane = "" }
    revoke   = { handler = "revoke.handler", reserve = 2, lane = "" }
    stop     = { handler = "stop.handler", reserve = 2, lane = "" }
    issue-a  = { handler = "issuer.handler", reserve = 1, lane = "A" }
    issue-b  = { handler = "issuer.handler", reserve = 1, lane = "B" }
    update-a = { handler = "lease.handler", reserve = 1, lane = "A" }
    update-b = { handler = "lease.handler", reserve = 1, lane = "B" }
  })
  oc_name = "${var.scope.project}-prod"
}

resource "aws_dynamodb_table" "origin" {
  for_each                    = local.oc == null ? toset([]) : toset(["state", "ledger"])
  name                        = "${local.oc_name}-ddb-origin-${each.key}"
  hash_key                    = "pk"
  billing_mode                = "PAY_PER_REQUEST"
  deletion_protection_enabled = true
  attribute {
    name = "pk"
    type = "S"
  }
  server_side_encryption {
    enabled     = true
    kms_key_arn = var.keys.operations
  }
  point_in_time_recovery { enabled = true }
  tags = { Name = "${local.oc_name}-ddb-origin-${each.key}", service = "ddb" }
}

resource "aws_iam_role" "origin" {
  for_each             = local.oc_jobs
  name                 = "${local.oc_name}-role-origin-${each.key}"
  permissions_boundary = local.oc.boundary_arn
  assume_role_policy = jsonencode({
    Version   = "2012-10-17"
    Statement = [{ Effect = "Allow", Principal = { Service = "lambda.amazonaws.com" }, Action = "sts:AssumeRole" }]
  })
  tags = { Name = "${local.oc_name}-role-origin-${each.key}", service = "role" }
}

resource "aws_kms_key" "proof" {
  for_each                 = local.oc_lanes
  description              = "Origin proof lane ${each.key}"
  key_usage                = "SIGN_VERIFY"
  customer_master_key_spec = "RSA_3072"
  deletion_window_in_days  = 30
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      { Effect = "Allow", Principal = { AWS = local.oc.administrator_arn }, Resource = "*",
      Action = ["kms:DescribeKey", "kms:GetKeyPolicy", "kms:PutKeyPolicy", "kms:GetPublicKey", "kms:GetKeyRotationStatus", "kms:DisableKey", "kms:EnableKey", "kms:ListResourceTags", "kms:TagResource", "kms:UntagResource"] },
      { Effect = "Allow", Principal = { AWS = aws_iam_role.origin["issue-${lower(each.key)}"].arn }, Action = "kms:Sign", Resource = "*",
      Condition = { StringEquals = { "kms:SigningAlgorithm" = "RSASSA_PSS_SHA_256" } } },
      { Effect = "Allow", Principal = { AWS = aws_iam_role.origin["update-${lower(each.key)}"].arn }, Action = "kms:Verify", Resource = "*",
      Condition = { StringEquals = { "kms:SigningAlgorithm" = "RSASSA_PSS_SHA_256" } } }
    ]
  })
  tags = { Name = "${local.oc_name}-kms-origin-proof-${lower(each.key)}", service = "kms" }
}

locals {
  oc_state  = try(aws_dynamodb_table.origin["state"].arn, null)
  oc_ledger = try(aws_dynamodb_table.origin["ledger"].arn, null)
  oc_write = {
    intake = ["pk", "received", "pending", "generation", "applied"]
    revoke = ["pk", "received", "pending", "generation", "applied", "slots"]
    stop   = ["pk", "stopped"]
  }
}

resource "aws_iam_role_policy" "origin" {
  for_each = local.oc_jobs
  name     = "${local.oc_name}-policy-origin-function"
  role     = aws_iam_role.origin[each.key].id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = concat(
      [{ Effect = "Allow", Action = ["logs:CreateLogStream", "logs:PutLogEvents"],
      Resource = "${aws_cloudwatch_log_group.origin[each.key].arn}:*" }],
      [{ Effect = "Deny", Action = ["iam:PassRole", "sts:AssumeRole", "lambda:InvokeFunction", "lambda:UpdateFunction*", "wafv2:*", "kms:PutKeyPolicy"], Resource = "*" }],
      startswith(each.key, "issue-") ? [] : [{ Effect = "Deny", Action = "kms:Sign", Resource = "*" }],
      # DynamoDB decrypts the table key in the name of the caller. The function cannot use the key directly.
      [{ Effect = "Allow", Action = "kms:Decrypt", Resource = var.keys.operations,
      Condition = { StringEquals = { "kms:ViaService" = "dynamodb.${var.scope.region}.amazonaws.com" } } }],
      each.key == "stop" || each.value.lane != "" ? [{
        Effect = "Allow", Action = "dynamodb:GetItem", Resource = local.oc_state,
        Condition = {
          "ForAllValues:StringEquals" = {
            "dynamodb:LeadingKeys" = startswith(each.key, "update-") ? [local.oc.target, "proof#${local.oc.target}"] : [local.oc.target]
          }
          Null = { "dynamodb:LeadingKeys" = "false" }
        }
      }] : [],
      each.key == "stop" ? [] : [{
        Effect = "Allow", Action = "dynamodb:GetItem", Resource = local.oc_ledger,
        Condition = {
          "ForAllValues:StringLike" = {
            "dynamodb:LeadingKeys" = each.value.lane != "" ? ["head#${local.oc.target}"] : concat(
              ["request#${local.oc.target}#*"], each.key == "revoke" ? ["retired#${local.oc.target}#*"] : []
            )
          }
          Null = { "dynamodb:LeadingKeys" = "false" }
        }
      }],
      each.value.lane != "" ? [{
        Effect = "Allow", Action = "dynamodb:GetItem", Resource = local.oc.sender_table_arn,
        Condition = {
          "ForAllValues:StringEquals" = { "dynamodb:LeadingKeys" = ["sender#${local.oc.target}"] }
          Null                        = { "dynamodb:LeadingKeys" = "false" }
        }
      }] : [],
      each.value.lane != "" ? [{
        Effect   = "Allow", Action = startswith(each.key, "issue-") ? "kms:Sign" : "kms:Verify",
        Resource = aws_kms_key.proof[each.value.lane].arn
      }] : [],
      each.key == "intake" ? [{ Effect = "Allow", Action = "kms:Verify", Resource = local.oc.sender_key }] : [],
      contains(["intake", "revoke"], each.key) ? [{
        Effect = "Allow", Action = "dynamodb:UpdateItem", Resource = local.oc_ledger,
        Condition = {
          "ForAnyValue:StringEquals" = { "dynamodb:EnclosingOperation" = ["TransactWriteItems"] }
          "ForAllValues:StringLike" = {
            "dynamodb:LeadingKeys" = concat(["head#${local.oc.target}"], each.key == "revoke" ? ["request#${local.oc.target}#*"] : [])
          }
          Null = { "dynamodb:LeadingKeys" = "false" }
        }
      }] : [],
      contains(["intake", "revoke"], each.key) ? [{
        Effect = "Allow", Action = "dynamodb:PutItem", Resource = local.oc_ledger,
        Condition = {
          "ForAnyValue:StringEquals" = { "dynamodb:EnclosingOperation" = ["TransactWriteItems"] }
          "ForAllValues:StringLike" = {
            "dynamodb:LeadingKeys" = [each.key == "intake" ? "request#${local.oc.target}#*" : "retired#${local.oc.target}#*"]
          }
          Null = { "dynamodb:LeadingKeys" = "false" }
        }
      }] : [],
      each.key == "revoke" ? [{
        Effect = "Allow", Action = "dynamodb:ConditionCheckItem", Resource = local.oc_ledger,
        Condition = {
          "ForAllValues:StringLike" = { "dynamodb:LeadingKeys" = ["retired#${local.oc.target}#*"] }
          Null                      = { "dynamodb:LeadingKeys" = "false" }
        }
      }] : [],
      each.key == "intake" || startswith(each.key, "update-") ? [{
        Effect = "Allow", Action = "dynamodb:ConditionCheckItem", Resource = local.oc.sender_table_arn,
        Condition = {
          "ForAllValues:StringEquals" = { "dynamodb:LeadingKeys" = ["sender#${local.oc.target}"] }
          Null                        = { "dynamodb:LeadingKeys" = "false" }
        }
      }] : [],
      startswith(each.key, "update-") ? [{
        Effect = "Allow", Action = "dynamodb:ConditionCheckItem", Resource = local.oc_ledger,
        Condition = {
          "ForAllValues:StringEquals" = { "dynamodb:LeadingKeys" = ["head#${local.oc.target}"] }
          Null                        = { "dynamodb:LeadingKeys" = "false" }
        }
      }] : [],
      startswith(each.key, "update-") ? [{
        Effect = "Allow", Action = "dynamodb:ConditionCheckItem", Resource = local.oc_state,
        Condition = {
          "ForAllValues:StringEquals" = {
            "dynamodb:LeadingKeys" = [local.oc.target]
            "dynamodb:Attributes"  = ["pk", "generation", "received", "applied", "stopped", "pending", "slots"]
          }
          Null = { "dynamodb:LeadingKeys" = "false", "dynamodb:Attributes" = "false" }
        }
      }] : [],
      startswith(each.key, "update-") ? [{
        Effect = "Allow", Action = "dynamodb:UpdateItem", Resource = local.oc_state,
        Condition = {
          "ForAnyValue:StringEquals" = { "dynamodb:EnclosingOperation" = ["TransactWriteItems"] }
          "ForAllValues:StringEquals" = {
            "dynamodb:LeadingKeys" = ["proof#${local.oc.target}"]
            "dynamodb:Attributes"  = ["pk", "until_epoch", "proof", "signature"]
          }
          Null = { "dynamodb:LeadingKeys" = "false", "dynamodb:Attributes" = "false" }
        }
      }] : [],
      each.key == "intake" ? [{
        Effect = "Allow", Action = "dynamodb:DeleteItem", Resource = local.oc_state,
        Condition = {
          "ForAnyValue:StringEquals"  = { "dynamodb:EnclosingOperation" = ["TransactWriteItems"] }
          "ForAllValues:StringEquals" = { "dynamodb:LeadingKeys" = ["proof#${local.oc.target}"] }
          Null                        = { "dynamodb:LeadingKeys" = "false" }
        }
      }] : [],
      contains(keys(local.oc_write), each.key) ? [{
        Effect = "Allow", Action = "dynamodb:UpdateItem", Resource = local.oc_state,
        Condition = {
          "ForAllValues:StringEquals" = {
            "dynamodb:LeadingKeys" = [local.oc.target]
            "dynamodb:Attributes"  = local.oc_write[each.key]
          }
          Null = { "dynamodb:LeadingKeys" = "false", "dynamodb:Attributes" = "false" }
        }
      }] : []
    )
  })
}

resource "aws_lambda_function" "origin" {
  for_each                       = local.oc_jobs
  function_name                  = "${local.oc_name}-lambda-origin-${each.key}"
  role                           = aws_iam_role.origin[each.key].arn
  runtime                        = "python3.13"
  architectures                  = ["arm64"]
  handler                        = each.value.handler
  s3_bucket                      = local.oc.bucket
  s3_key                         = local.oc.object_key
  s3_object_version              = local.oc.object_version
  code_sha256                    = local.oc.code_hash
  reserved_concurrent_executions = each.value.reserve
  timeout                        = 3
  publish                        = true
  environment {
    variables = merge({
      TARGET       = local.oc.target
      STATE_TABLE  = aws_dynamodb_table.origin["state"].name
      LEDGER_TABLE = aws_dynamodb_table.origin["ledger"].name
      SENDER_TABLE = split("/", local.oc.sender_table_arn)[1]
      SENDER_KEY   = local.oc.sender_key
    }, each.value.lane == "" ? {} : { LANE = each.value.lane, PROOF_KEY = aws_kms_key.proof[each.value.lane].arn })
  }
  depends_on = [aws_iam_role_policy.origin]
  tags       = { Name = "${local.oc_name}-lambda-origin-${each.key}", service = "lambda" }
}

resource "aws_iam_role" "origin_lane" {
  for_each             = local.oc_lanes
  name                 = "${local.oc_name}-role-origin-loop-${lower(each.key)}"
  permissions_boundary = local.oc.boundary_arn
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{ Effect = "Allow", Principal = { Service = "states.amazonaws.com" }, Action = "sts:AssumeRole",
      Condition = { StringEquals = { "aws:SourceAccount" = var.scope.account_id },
    ArnEquals = { "aws:SourceArn" = "arn:aws:states:${var.scope.region}:${var.scope.account_id}:stateMachine:${local.oc_name}-sfn-origin-loop-${lower(each.key)}" } } }]
  })
  tags = { Name = "${local.oc_name}-role-origin-loop-${lower(each.key)}", service = "role" }
}

resource "aws_iam_role_policy" "origin_lane" {
  for_each = local.oc_lanes
  name     = "${local.oc_name}-policy-invoke-lane"
  role     = aws_iam_role.origin_lane[each.key].id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      { Effect = "Allow", Action = "lambda:InvokeFunction",
      Resource = [for job in ["issue", "update"] : aws_lambda_function.origin["${job}-${lower(each.key)}"].qualified_arn] },
      { Effect = "Allow", Action = ["kms:Decrypt", "kms:GenerateDataKey"], Resource = var.keys.operations,
      Condition = { StringEquals = { "kms:EncryptionContext:aws:states:stateMachineArn" = "arn:aws:states:${var.scope.region}:${var.scope.account_id}:stateMachine:${local.oc_name}-sfn-origin-loop-${lower(each.key)}" } } }
    ]
  })
}

resource "aws_sfn_state_machine" "origin_lane" {
  for_each = local.oc_lanes
  name     = "${local.oc_name}-sfn-origin-loop-${lower(each.key)}"
  role_arn = aws_iam_role.origin_lane[each.key].arn
  type     = "STANDARD"
  definition = templatefile("${path.module}/../../../ops/state-machines/certificate_lease.asl.json", {
    issuer    = aws_lambda_function.origin["issue-${lower(each.key)}"].qualified_arn
    installer = aws_lambda_function.origin["update-${lower(each.key)}"].qualified_arn
  })
  encryption_configuration {
    type                              = "CUSTOMER_MANAGED_KMS_KEY"
    kms_key_id                        = var.keys.operations
    kms_data_key_reuse_period_seconds = 300
  }
  depends_on = [aws_iam_role_policy.origin_lane]
  tags       = { Name = "${local.oc_name}-sfn-origin-loop-${lower(each.key)}", service = "sfn" }
}

output "origin_review" {
  value = local.oc == null ? null : {
    target          = local.oc.target
    table_arn       = local.oc_state
    key_arns        = { for k, key in aws_kms_key.proof : k => key.arn }
    reserved        = sum([for j in values(local.oc_jobs) : j.reserve])
    lanes           = sort(tolist(local.oc_lanes))
    activation      = false
    sender_required = true
  }
}


resource "aws_cloudwatch_log_group" "origin" {
  for_each          = local.oc_jobs
  name              = "/aws/lambda/${local.oc_name}-lambda-origin-${each.key}"
  retention_in_days = 30
  kms_key_id        = var.keys.logs
  tags              = { Name = "${local.oc_name}-logs-origin-${each.key}", service = "logs" }
}

resource "aws_cloudwatch_metric_alarm" "origin_failure" {
  for_each            = local.oc_jobs
  alarm_name          = "${local.oc_name}-alarm-origin-${each.key}"
  comparison_operator = "GreaterThanOrEqualToThreshold"
  evaluation_periods  = 1
  metric_name         = "Errors"
  namespace           = "AWS/Lambda"
  period              = 60
  statistic           = "Sum"
  threshold           = 1
  dimensions          = { FunctionName = aws_lambda_function.origin[each.key].function_name }
  alarm_actions       = [var.topic_arn]
  actions_enabled     = false
  treat_missing_data  = "missing"
  tags                = { Name = "${local.oc_name}-alarm-origin-${each.key}", service = "alarm" }
}
