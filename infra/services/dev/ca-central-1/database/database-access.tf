# Pre-implementation (local branch asset): DB subnet group, database security group
# and TLS parameter group (infra/modules/database_access) for this root. It follows
# the root's M2a rule: the input stays null, so nothing is created and the existing
# activation state is unchanged. Once authorized, its outputs feed
# configuration.rds_postgres.subnet_group / security_group_ids / parameter_group_name.

variable "database_access" {
  description = "Database boundary candidate: engine (Technology Selection relational_database), parameter group family, VPC and database subnets (network root output network_data_tier) and approved source security groups."
  type = object({
    engine                             = string
    parameter_group_family             = string
    vpc_id                             = string
    database_subnet_ids                = map(string)
    database_subnet_azs                = map(string)
    approved_source_security_group_ids = map(string)
  })
  default = null
  validation {
    condition     = var.database_access == null
    error_message = "M2a draft only. database_access must remain null pending authorization."
  }
}

module "database_access" {
  source   = "../../../../modules/database_access"
  for_each = var.database_access == null ? {} : { candidate = var.database_access }

  expected_scope                     = { environment = var.scope.environment, partition = var.scope.partition, region = var.scope.region, account_id = var.scope.account_id }
  name_prefix                        = "${var.scope.project}-${var.scope.environment}"
  engine                             = each.value.engine
  parameter_group_family             = each.value.parameter_group_family
  vpc_id                             = each.value.vpc_id
  database_subnet_ids                = each.value.database_subnet_ids
  database_subnet_azs                = each.value.database_subnet_azs
  approved_source_security_group_ids = each.value.approved_source_security_group_ids
}

output "database_access_candidate" {
  value = { for k, m in module.database_access : k => { db_subnet_group_name = m.db_subnet_group_name, security_group_id = m.security_group_id, parameter_group_name = m.parameter_group_name, client_tls_contract = m.client_tls_contract } }
}

# IAM database authentication hand-off for infra/modules/workload_identity
# (platform-addons root input workload_identity.database_iam_auth.resource_id). Null
# while the database configuration stays null.
output "database_iam_auth_resource_id_candidate" {
  value = module.rds_postgres.iam_auth_resource_id
}
