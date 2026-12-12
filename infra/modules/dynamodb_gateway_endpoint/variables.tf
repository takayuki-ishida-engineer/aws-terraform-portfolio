variable "expected_scope" {
  description = "Explicit workload scope; the root restricts the provider account and Region."
  type        = object({ environment = string, partition = string, region = string, account_id = string })
  nullable    = false
  validation {
    condition     = contains(["dev", "stg", "prod"], var.expected_scope.environment) && var.expected_scope.partition == "aws" && var.expected_scope.region == "ca-central-1" && can(regex("^[0-9]{12}$", var.expected_scope.account_id))
    error_message = "Expected scope must identify dev/stg/prod, aws, ca-central-1 and an explicit 12-digit account."
  }
}

variable "name_prefix" {
  description = "Required <project>-<env> naming prefix."
  type        = string
  nullable    = false
  validation {
    condition     = can(regex("^[a-z][a-z0-9-]{0,18}[a-z0-9]$", var.name_prefix))
    error_message = "name_prefix must be 2-20 lowercase letters, digits or hyphens."
  }
}

variable "vpc_id" {
  description = "Existing VPC (network root output network.vpc_id)."
  type        = string
  nullable    = false
  validation {
    condition     = can(regex("^vpc-([0-9a-f]{8}|[0-9a-f]{17})$", var.vpc_id))
    error_message = "vpc_id must be a VPC ID."
  }
}

variable "route_table_ids" {
  description = "Explicit private per-AZ route tables (network root output network.private_route_table_ids) that get the DynamoDB prefix-list route. Public and database tables are not listed."
  type        = set(string)
  nullable    = false
  validation {
    condition     = length(var.route_table_ids) > 0 && alltrue([for id in var.route_table_ids : can(regex("^rtb-([0-9a-f]{8}|[0-9a-f]{17})$", id))])
    error_message = "route_table_ids needs one or more route table IDs."
  }
}

variable "policy_json" {
  description = "Endpoint policy: 2012-10-17 Allow statements only, Principal \"*\" narrowed by mandatory same-account aws:PrincipalArn role conditions, explicit ca-central-1 table / index ARNs of this account and data-plane item actions only."
  type        = string
  nullable    = false
  validation {
    condition = try(
      jsondecode(var.policy_json).Version == "2012-10-17" &&
      length(setsubtract(toset(keys(jsondecode(var.policy_json))), toset(["Version", "Statement"]))) == 0 &&
      length(jsondecode(var.policy_json).Statement) > 0 &&
      alltrue([for statement in jsondecode(var.policy_json).Statement :
        statement.Effect == "Allow" &&
        length(setsubtract(toset(keys(statement)), toset(["Sid", "Effect", "Principal", "Action", "Resource", "Condition"]))) == 0 &&
        statement.Principal == "*" &&
        toset(keys(statement.Condition)) == toset(["ArnEquals"]) &&
        toset(keys(statement.Condition.ArnEquals)) == toset(["aws:PrincipalArn"]) &&
        alltrue([for principal in try(tolist(statement.Condition.ArnEquals["aws:PrincipalArn"]), [statement.Condition.ArnEquals["aws:PrincipalArn"]]) : can(regex("^arn:aws:iam::${var.expected_scope.account_id}:role/([A-Za-z0-9_+=,.@-]+/)*[A-Za-z0-9_+=,.@-]{1,64}$", principal))]) &&
        alltrue([for action in try(tolist(statement.Action), [statement.Action]) : contains(["dynamodb:GetItem", "dynamodb:BatchGetItem", "dynamodb:Query", "dynamodb:Scan", "dynamodb:PutItem", "dynamodb:UpdateItem", "dynamodb:DeleteItem", "dynamodb:BatchWriteItem", "dynamodb:ConditionCheckItem", "dynamodb:DescribeTable"], action)]) &&
        alltrue([for resource in try(tolist(statement.Resource), [statement.Resource]) : can(regex("^arn:aws:dynamodb:ca-central-1:${var.expected_scope.account_id}:table/[A-Za-z0-9_.-]{3,255}(/index/[A-Za-z0-9_.-]{3,255})?$", resource))])
    ]), false)
    error_message = "The DynamoDB endpoint policy must use 2012-10-17 Allow statements, Principal=*, same-account ArnEquals aws:PrincipalArn role conditions, explicit same-account ca-central-1 table/index ARNs and data-plane item actions only (no wildcard)."
  }
}

variable "tags" {
  description = "Additional resource tags."
  type        = map(string)
  default     = {}
  nullable    = false
}
