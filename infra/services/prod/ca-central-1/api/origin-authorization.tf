# T04. Candidate only. Verify the signatures of both immutable handoffs outside Terraform
# before planning and again before applying. Typed metadata alone is never an approval.
variable "prod_origin_authorization" {
  type = object({
    api                  = string
    target               = string
    generation           = number
    table_arn            = string
    key_fingerprints     = map(string)
    issuer               = string
    client_id            = string
    identifier           = string
    config_sha256        = string
    bundle_bucket        = string
    bundle_key           = string
    bundle_version       = string
    bundle_sha256_base64 = string
    boundary_arn         = string
    approval_sha256      = string
    edge = object({
      scope         = object({ project = string, environment = string, account_id = string, region = string, partition = string })
      state_key     = string
      state_version = string
      module        = string
      arn           = string
      id            = string
      generation    = number
      guard_sha256  = string
      blocked       = bool
    })
    create_domain = bool
    stage_association = optional(object({
      arn             = string
      stage_arn       = string
      generation      = number
      receipt_sha256  = string
      blocking_proven = bool
      domain_on_stage = optional(string)
    }))
  })
  default = null
  validation {
    condition     = var.prod_origin_authorization == null
    error_message = "Closed draft. PROD origin authorization must remain null."
  }
  validation {
    condition = var.prod_origin_authorization == null ? var.rest_private_integration == null : try(
      var.prod_origin_authorization.api == module.api_gateway_rest.rest_core.rest_api_id &&
      var.prod_origin_authorization.issuer == module.cognito_auth.authentication.issuer_url &&
      var.prod_origin_authorization.client_id == module.cognito_auth.authentication.app_client_id &&
      var.prod_origin_authorization.identifier == module.cognito_auth.authentication.resource_server_identifier &&
      var.prod_origin_authorization.target == var.rest_private_integration.origin_domain.domain_name &&
      var.prod_origin_authorization.edge.scope == var.scope &&
      var.prod_origin_authorization.edge.state_key == "${var.project}/prod/ca-central-1/edge/terraform.tfstate" &&
      !contains(["", "null", "latest"], lower(trimspace(var.prod_origin_authorization.edge.state_version))) &&
      var.prod_origin_authorization.edge.module == "module.waf_protection[\"api\"]" &&
      can(regex("^[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}$", var.prod_origin_authorization.edge.id)) &&
      var.prod_origin_authorization.edge.arn == "arn:aws:wafv2:ca-central-1:${var.aws_account_id}:regional/webacl/${local.name_prefix}-waf-api/${var.prod_origin_authorization.edge.id}" &&
      var.prod_origin_authorization.edge.arn == var.rest_private_integration.waf_ref.regional_waf_acl_arn &&
      var.prod_origin_authorization.edge.arn == var.private_candidate.regional_acl &&
      var.prod_origin_authorization.edge.generation >= 1 && floor(var.prod_origin_authorization.edge.generation) == var.prod_origin_authorization.edge.generation &&
      (var.prod_origin_authorization.create_domain ? true : var.prod_origin_authorization.edge.blocked) &&
      var.prod_origin_authorization.table_arn == "arn:aws:dynamodb:ca-central-1:${var.aws_account_id}:table/${local.name_prefix}-ddb-origin-state" &&
      can(regex("^arn:aws:iam::${var.aws_account_id}:policy/[A-Za-z0-9_./+=,@-]+$", var.prod_origin_authorization.boundary_arn)) &&
      alltrue([for v in [var.prod_origin_authorization.edge.guard_sha256, var.prod_origin_authorization.approval_sha256, var.prod_origin_authorization.config_sha256] : can(regex("^[a-f0-9]{64}$", v))]) &&
      can(regex("^[A-Za-z0-9+/]{43}=$", var.prod_origin_authorization.bundle_sha256_base64)) &&
      can(regex("^[a-z0-9][a-z0-9-]{1,61}[a-z0-9]$", var.prod_origin_authorization.bundle_bucket)) &&
      can(regex("^origin-admission/[a-f0-9]{64}[.]zip$", var.prod_origin_authorization.bundle_key)) &&
      !contains(["", "null", "latest"], lower(trimspace(var.prod_origin_authorization.bundle_version))), false
    )
    error_message = "Bind the signed admission bundle to Core, the independent edge receipt and both exact Regional ACL references."
  }
}

locals {
  admission_name = "${local.name_prefix}-lambda-origin-admission"
  admission      = var.prod_origin_authorization == null ? {} : { prod = var.prod_origin_authorization }
}

resource "aws_cloudwatch_log_group" "origin_admission" {
  for_each          = local.admission
  name              = "/aws/lambda/${local.admission_name}"
  retention_in_days = 365
  kms_key_id        = var.rest_private_integration.key_ref.keys["logs"].key_arn
  tags              = merge(var.tags, { Name = "${local.name_prefix}-logs-origin-admission", service = "logs" })
}

resource "aws_iam_role" "origin_admission" {
  for_each             = local.admission
  name                 = "${local.name_prefix}-role-sec-origin-admission"
  permissions_boundary = each.value.boundary_arn
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect    = "Allow"
      Principal = { Service = "lambda.amazonaws.com" }
      Action    = "sts:AssumeRole"
    }]
  })
  tags = merge(var.tags, { Name = "${local.name_prefix}-role-sec-origin-admission", service = "role" })
}

resource "aws_iam_role_policy" "origin_admission" {
  for_each = local.admission
  name     = "${local.name_prefix}-policy-sec-origin-admission-read"
  role     = aws_iam_role.origin_admission[each.key].id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect   = "Allow"
        Action   = "dynamodb:GetItem"
        Resource = each.value.table_arn
        Condition = {
          "ForAnyValue:StringEquals"  = { "dynamodb:EnclosingOperation" = ["TransactGetItems"] }
          "ForAllValues:StringEquals" = { "dynamodb:LeadingKeys" = [each.value.target, "proof#${each.value.target}"] }
          Null                        = { "dynamodb:LeadingKeys" = "false" }
        }
      },
      {
        # The state table is encrypted with the operations key. Only DynamoDB may use it for this reader.
        Effect    = "Allow"
        Action    = "kms:Decrypt"
        Resource  = var.rest_private_integration.key_ref.keys["ops"].key_arn
        Condition = { StringEquals = { "kms:ViaService" = "dynamodb.ca-central-1.amazonaws.com" } }
      },
      {
        Effect   = "Allow"
        Action   = ["logs:CreateLogStream", "logs:PutLogEvents"]
        Resource = "${aws_cloudwatch_log_group.origin_admission[each.key].arn}:log-stream:*"
      }
    ]
  })
}

resource "aws_lambda_function" "origin_admission" {
  for_each                       = local.admission
  function_name                  = local.admission_name
  role                           = aws_iam_role.origin_admission[each.key].arn
  s3_bucket                      = each.value.bundle_bucket
  s3_key                         = each.value.bundle_key
  s3_object_version              = each.value.bundle_version
  code_sha256                    = each.value.bundle_sha256_base64
  handler                        = "authorize.handler"
  runtime                        = "python3.13"
  architectures                  = ["arm64"]
  memory_size                    = 512
  timeout                        = 5
  reserved_concurrent_executions = 32
  publish                        = true
  tags                           = merge(var.tags, { Name = "${local.admission_name}", service = "lambda" })
  depends_on                     = [aws_iam_role_policy.origin_admission]
  environment {
    variables = {
      STATE_TABLE   = split("/", each.value.table_arn)[1]
      TARGET        = each.value.target
      CONFIG_SHA256 = each.value.config_sha256
    }
  }
  lifecycle {
    postcondition {
      condition     = self.code_sha256 == each.value.bundle_sha256_base64
      error_message = "The deployed bytes must match the reviewed package before binding the authorizer."
    }
  }
}

output "prod_origin_authorization" {
  description = "Planned authorization metadata only. No publication, live receipt or activation."
  value       = try(module.rest_private_integration["this"].prod_origin_authorization, null)
}
