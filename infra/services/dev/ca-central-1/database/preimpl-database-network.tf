# Pre-implementation (local branch asset): database network tier and DynamoDB gateway
# endpoint, created in the existing VPC beside the Core network root, whose vpc module,
# addresses and closure-pinned checker stay unchanged. Both inputs follow the root's
# M2a rule: they stay null, so nothing is created.
#
# Hand-off: module.vpc_database_tier outputs database_subnet_ids / database_subnet_azs
# are the database_access inputs of the same names (database-access.tf).

variable "database_tier" {
  description = "Dedicated database subnets (two or more AZs, local route only) in the network root's VPC: vpc_id and vpc_cidr from the network root, CIDRs from untracked local.auto.tfvars."
  type = object({
    vpc_id   = string
    vpc_cidr = string
    subnets = map(object({
      cidr_block        = string
      availability_zone = string
    }))
  })
  default = null
  validation {
    condition     = var.database_tier == null
    error_message = "M2a draft only. database_tier must remain null pending authorization."
  }
}

variable "dynamodb_gateway_endpoint" {
  description = "DynamoDB gateway endpoint on explicit private route tables, with a role/table-scoped policy."
  type = object({
    vpc_id          = string
    route_table_ids = set(string)
    policy_json     = string
  })
  default = null
  validation {
    condition     = var.dynamodb_gateway_endpoint == null
    error_message = "M2a draft only. dynamodb_gateway_endpoint must remain null pending authorization."
  }
}

module "vpc_database_tier" {
  source   = "../../../../modules/vpc_database_tier"
  for_each = var.database_tier == null ? {} : { candidate = var.database_tier }

  expected_scope   = { environment = var.scope.environment, partition = var.scope.partition, region = var.scope.region, account_id = var.scope.account_id }
  name_prefix      = "${var.scope.project}-${var.scope.environment}"
  vpc_id           = each.value.vpc_id
  vpc_cidr         = each.value.vpc_cidr
  database_subnets = each.value.subnets
}

module "dynamodb_gateway_endpoint" {
  source   = "../../../../modules/dynamodb_gateway_endpoint"
  for_each = var.dynamodb_gateway_endpoint == null ? {} : { candidate = var.dynamodb_gateway_endpoint }

  expected_scope  = { environment = var.scope.environment, partition = var.scope.partition, region = var.scope.region, account_id = var.scope.account_id }
  name_prefix     = "${var.scope.project}-${var.scope.environment}"
  vpc_id          = each.value.vpc_id
  route_table_ids = each.value.route_table_ids
  policy_json     = each.value.policy_json
}

output "database_tier_candidate" {
  value = { for k, m in module.vpc_database_tier : k => { database_subnet_ids = m.database_subnet_ids, database_subnet_azs = m.database_subnet_azs, route_table_id = m.route_table_id } }
}

output "dynamodb_gateway_endpoint_candidate" {
  value = { for k, m in module.dynamodb_gateway_endpoint : k => { endpoint_id = m.endpoint_id, prefix_list_id = m.prefix_list_id } }
}
