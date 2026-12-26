# Lambda functions with a protected security role (name prefix <project>-<env>-role-sec-).
# Used by the threat response, the certificate rotation and the approved operations.
#
# Every function has its own role, and the permissions boundary of that role is exactly
# its own list plus its own log group. A policy that somebody attaches later can therefore
# never add a right. The organization policy lets only the deployment role change these
# roles, and the threat response never touches them.

locals {
  prefix    = "${var.scope.project}-${var.scope.environment}"
  log_names = { for k, f in var.functions : k => "/aws/lambda/${f.name}" }
}

resource "aws_iam_policy" "ceiling" {
  for_each    = var.functions
  name        = "${local.prefix}-policy-sec-ceiling-${each.key}"
  description = "Permissions boundary of the function role ${each.key}: exactly its own list."
  policy = jsonencode({ Version = "2012-10-17", Statement = concat(jsondecode(each.value.statements), [{
    Sid      = "OwnLog"
    Effect   = "Allow"
    Action   = ["logs:CreateLogStream", "logs:PutLogEvents"]
    Resource = "arn:aws:logs:${var.scope.region}:${var.scope.account_id}:log-group:${local.log_names[each.key]}:*"
  }]) })
  tags = { Name = "${local.prefix}-policy-sec-ceiling-${each.key}", service = "policy" }
}

module "function" {
  source   = "../lambda_workload"
  for_each = var.functions

  function_name                  = each.value.name
  description                    = each.value.description
  s3_bucket                      = var.artifact.s3_bucket
  s3_key                         = var.artifact.s3_key
  s3_object_version              = var.artifact.s3_object_version
  runtime                        = "python3.13"
  handler                        = each.value.handler
  architecture                   = "arm64"
  memory_size                    = each.value.memory_size
  timeout                        = each.value.timeout
  reserved_concurrent_executions = each.value.reserved_concurrency
  environment_variables          = each.value.environment
  log_group_name                 = local.log_names[each.key]
  log_retention_in_days          = 365
  log_kms_key_arn                = var.log_key_arn
  policy_name                    = "${local.prefix}-policy-sec-${each.key}-log"
  role_name                      = "${local.prefix}-role-sec-${each.key}"
  permissions_boundary_arn       = aws_iam_policy.ceiling[each.key].arn
  partition                      = var.scope.partition
  account_id                     = var.scope.account_id
  region                         = var.scope.region
}

resource "aws_iam_role_policy" "this" {
  for_each = var.functions
  name     = "${local.prefix}-policy-sec-${each.key}"
  role     = module.function[each.key].execution_role_name
  policy   = jsonencode({ Version = "2012-10-17", Statement = jsondecode(each.value.statements) })
}
