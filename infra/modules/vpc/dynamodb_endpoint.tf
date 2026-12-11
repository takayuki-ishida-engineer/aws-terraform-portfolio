# Pre-implementation (local branch asset): optional DynamoDB gateway endpoint
# (Architecture 01 "DynamoDB endpoint if needed"; Ops state tables). Same policy
# discipline as the S3 gateway endpoint: Principal "*" narrowed by mandatory
# aws:PrincipalArn role conditions, explicit table ARNs and data-plane actions only.

variable "dynamodb_gateway_endpoint" {
  description = "Optional DynamoDB gateway endpoint (per_az only) associated with explicit private AZ tables, with a scoped role/table policy. null (default) creates nothing."
  type = object({
    private_route_table_azs = set(string)
    policy_json             = string
  })
  default = null

  validation {
    condition = var.dynamodb_gateway_endpoint == null || try(
      length(var.dynamodb_gateway_endpoint.private_route_table_azs) > 0 &&
      jsondecode(var.dynamodb_gateway_endpoint.policy_json).Version == "2012-10-17" &&
      length(setsubtract(toset(keys(jsondecode(var.dynamodb_gateway_endpoint.policy_json))), toset(["Version", "Statement"]))) == 0 &&
      length(jsondecode(var.dynamodb_gateway_endpoint.policy_json).Statement) > 0 &&
      alltrue([for statement in jsondecode(var.dynamodb_gateway_endpoint.policy_json).Statement :
        statement.Effect == "Allow" &&
        length(setsubtract(toset(keys(statement)), toset(["Sid", "Effect", "Principal", "Action", "Resource", "Condition"]))) == 0 &&
        statement.Principal == "*" &&
        toset(keys(statement.Condition)) == toset(["ArnEquals"]) &&
        toset(keys(statement.Condition.ArnEquals)) == toset(["aws:PrincipalArn"]) &&
        alltrue([for principal in try(tolist(statement.Condition.ArnEquals["aws:PrincipalArn"]), [statement.Condition.ArnEquals["aws:PrincipalArn"]]) : can(regex("^arn:aws:iam::[0-9]{12}:role/([A-Za-z0-9_+=,.@-]+/)*[A-Za-z0-9_+=,.@-]{1,64}$", principal))]) &&
        alltrue([for action in try(tolist(statement.Action), [statement.Action]) : contains(["dynamodb:GetItem", "dynamodb:BatchGetItem", "dynamodb:Query", "dynamodb:Scan", "dynamodb:PutItem", "dynamodb:UpdateItem", "dynamodb:DeleteItem", "dynamodb:BatchWriteItem", "dynamodb:ConditionCheckItem", "dynamodb:DescribeTable"], action)]) &&
        alltrue([for resource in try(tolist(statement.Resource), [statement.Resource]) : can(regex("^arn:aws:dynamodb:ca-central-1:[0-9]{12}:table/[A-Za-z0-9_.-]{3,255}(/index/[A-Za-z0-9_.-]{3,255})?$", resource))])
    ]), false)
    error_message = "DynamoDB endpoint policy must use 2012-10-17 Allow statements, Principal=*, ArnEquals aws:PrincipalArn role conditions, explicit ca-central-1 table/index ARNs and data-plane item actions only (no wildcard)."
  }
}

resource "aws_vpc_endpoint" "dynamodb" {
  count = local.per_az && var.dynamodb_gateway_endpoint != null ? 1 : 0

  vpc_id            = aws_vpc.this.id
  vpc_endpoint_type = "Gateway"
  service_name      = "com.amazonaws.${try(var.expected_scope.region, "")}.dynamodb"
  policy            = var.dynamodb_gateway_endpoint.policy_json
  route_table_ids   = [for az in sort(tolist(var.dynamodb_gateway_endpoint.private_route_table_azs)) : aws_route_table.private_by_az[az].id if contains(local.private_azs, az)]
  tags              = merge(var.tags, { Name = "${var.name_prefix}-vpce-dynamodb", service = "vpce" })

  lifecycle {
    precondition {
      condition     = length(setsubtract(var.dynamodb_gateway_endpoint.private_route_table_azs, local.private_azs)) == 0
      error_message = "The DynamoDB gateway endpoint may associate only existing private AZ tables."
    }
    precondition {
      condition = alltrue([for statement in jsondecode(var.dynamodb_gateway_endpoint.policy_json).Statement : alltrue([
        for principal in try(tolist(statement.Condition.ArnEquals["aws:PrincipalArn"]), [statement.Condition.ArnEquals["aws:PrincipalArn"]]) : split(":", principal)[4] == var.expected_scope.account_id
      ])])
      error_message = "DynamoDB endpoint principal conditions must belong to the expected account."
    }
  }
}

output "dynamodb_endpoint_id" {
  description = "DynamoDB gateway endpoint ID, or null."
  value       = try(aws_vpc_endpoint.dynamodb[0].id, null)
}
