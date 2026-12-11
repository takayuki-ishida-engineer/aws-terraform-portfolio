# Pre-implementation (local branch asset): optional network extensions passed to
# the vpc module. Committed defaults ({} / null) keep the DEV network unchanged.

variable "database_subnets" {
  description = "Optional dedicated DB subnets (two or more AZs, no internet route). Real CIDRs go in untracked local.auto.tfvars."
  type = map(object({
    cidr_block        = string
    availability_zone = string
  }))
  default  = {}
  nullable = false
}

variable "inspection" {
  description = "Optional Network Firewall inspection tier (firewall subnets, protected AZs, phase-2 firewall endpoint IDs from the network-protection root)."
  type = object({
    firewall_subnets = map(object({
      cidr_block        = string
      availability_zone = string
    }))
    protected_private_azs       = set(string)
    firewall_endpoint_ids_by_az = optional(map(string), {})
  })
  default = null
}

variable "dynamodb_gateway_endpoint" {
  description = "Optional DynamoDB gateway endpoint with a role/table-scoped policy."
  type = object({
    private_route_table_azs = set(string)
    policy_json             = string
  })
  default = null
}

output "network_extensions" {
  description = "Additive hand-off for the database and network-protection roots (does not change network / network_v2)."
  value = {
    interface_version         = 1
    scope                     = { environment = local.environment, region = local.region, partition = "aws", account_id = var.aws_account_id }
    vpc_id                    = module.network.vpc_id
    database_subnet_ids       = module.network.database_subnet_ids
    database_subnet_azs       = module.network.database_subnet_azs
    database_route_table_id   = module.network.database_route_table_id
    firewall_subnet_ids_by_az = module.network.firewall_subnet_ids_by_az
    inspection_active_azs     = module.network.inspection_active_azs
    dynamodb_endpoint_id      = module.network.dynamodb_endpoint_id
  }
}
