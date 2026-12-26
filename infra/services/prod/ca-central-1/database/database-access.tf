# Narrow producer projections. Scope and shape alone do not authorize activation.
variable "database_network_reference" {
  type = object({
    interface_version = number
    scope             = object({ project = string, environment = string, partition = string, account_id = string, region = string })
    vpc_id            = string
    subnets = map(object({
      tier                 = string
      subnet_key           = string
      subnet_id            = string
      vpc_id               = string
      availability_zone    = string
      availability_zone_id = string
      route_table_id       = string
    }))
  })
  default = null

  validation {
    condition = var.database_network_reference == null ? true : try(
      var.database_network_reference.interface_version == 1 &&
      var.database_network_reference.scope == var.scope &&
      can(regex("^vpc-([0-9a-f]{8}|[0-9a-f]{17})$", var.database_network_reference.vpc_id)) &&
      length(distinct([for r in var.database_network_reference.subnets : r.subnet_id])) == length(var.database_network_reference.subnets) &&
      alltrue([for key, r in var.database_network_reference.subnets :
        key == "${r.tier}/${r.subnet_key}" && trimspace(r.subnet_key) != "" &&
        contains(["private", "public", "firewall", "database", "warehouse"], r.tier) &&
        r.vpc_id == var.database_network_reference.vpc_id &&
        can(regex("^subnet-([0-9a-f]{8}|[0-9a-f]{17})$", r.subnet_id)) &&
        can(regex("^rtb-([0-9a-f]{8}|[0-9a-f]{17})$", r.route_table_id)) &&
        can(regex("^${var.scope.region}[a-z]$", r.availability_zone)) &&
        can(regex("^[a-z]{3,5}[0-9]+-az[1-9][0-9]*$", r.availability_zone_id)) &&
        alltrue([for other in var.database_network_reference.subnets :
          (r.availability_zone == other.availability_zone) == (r.availability_zone_id == other.availability_zone_id)
        ])
    ]), false)
    error_message = "Require scoped network_subnet_capacity_candidate v1 with unique subnet IDs and consistent tier, VPC, route table and AZ metadata."
  }
}

variable "database_compute_reference" {
  type = object({
    schema_version         = number
    scope                  = object({ project = string, environment = string, partition = string, account_id = string, region = string })
    vpc_id                 = string
    cluster_name           = string
    cluster_arn            = string
    node_security_group_id = string
  })
  default = null

  validation {
    condition = var.database_compute_reference == null ? true : try(
      var.database_compute_reference.schema_version == 1 &&
      var.database_compute_reference.scope == var.scope &&
      var.database_compute_reference.cluster_name == "${var.scope.project}-${var.scope.environment}-eks" &&
      var.database_compute_reference.cluster_arn == "arn:${var.scope.partition}:eks:${var.scope.region}:${var.scope.account_id}:cluster/${var.database_compute_reference.cluster_name}" &&
      can(regex("^vpc-([0-9a-f]{8}|[0-9a-f]{17})$", var.database_compute_reference.vpc_id)) &&
      can(regex("^sg-([0-9a-f]{8}|[0-9a-f]{17})$", var.database_compute_reference.node_security_group_id)) &&
    (var.database_network_reference == null ? true : var.database_compute_reference.vpc_id == var.database_network_reference.vpc_id), false)
    error_message = "Require the scoped platform compute_reference_candidate v1 and its custom node SG in the same VPC."
  }
}

variable "database_key_ref" {
  type    = object({ keys = map(object({ key_arn = string, alias_name = string })) })
  default = null

  validation {
    condition = var.database_key_ref == null ? true : try(
      toset(keys(var.database_key_ref.keys)) == toset(["logs", "data", "ops", "security", "backup", "eks-secrets"]) &&
      length(distinct([for k in var.database_key_ref.keys : k.key_arn])) == 6 &&
      alltrue([for domain, k in var.database_key_ref.keys :
        k.alias_name == "alias/${var.scope.project}-${var.scope.environment}-kms-${domain}" &&
        can(regex("^arn:${var.scope.partition}:kms:${var.scope.region}:${var.scope.account_id}:key/[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$", k.key_arn))
    ]), false)
    error_message = "Require all six key-ref domains with distinct scoped UUID key ARNs and canonical aliases."
  }
}

locals {
  database_subnet_records = try({
    for record in var.database_network_reference.subnets : record.subnet_key => record if record.tier == "database"
  }, {})
  database_subnet_ids    = tomap({ for k, r in local.database_subnet_records : k => r.subnet_id })
  database_subnet_azs    = tomap({ for k, r in local.database_subnet_records : k => r.availability_zone })
  database_subnet_az_ids = tomap({ for k, r in local.database_subnet_records : k => r.availability_zone_id })
  database_sources       = var.database_compute_reference == null ? null : tomap({ "eks-node" = var.database_compute_reference.node_security_group_id })
}

variable "database_access" {
  description = "Reviewed engine and family with equality assertions against the network and platform projections."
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
    condition = var.database_access == null ? true : try(
      var.database_network_reference.scope == var.scope && var.database_compute_reference.scope == var.scope &&
      var.database_access.vpc_id == var.database_network_reference.vpc_id &&
      var.database_network_reference.vpc_id == var.database_compute_reference.vpc_id &&
      length(distinct(values(local.database_subnet_ids))) >= 2 &&
      length(distinct(values(local.database_subnet_azs))) >= 2 &&
      length(distinct(values(local.database_subnet_az_ids))) >= 2 &&
      length(distinct([for r in local.database_subnet_records : r.route_table_id])) == 1 &&
      var.database_access.database_subnet_ids == local.database_subnet_ids &&
      var.database_access.database_subnet_azs == local.database_subnet_azs &&
    var.database_access.approved_source_security_group_ids == local.database_sources, false)
    error_message = "Require exact database-tier subnets across two or more AZs on one isolated route table and only the same-VPC EKS node SG."
  }

  validation {
    condition = var.database_access == null ? true : try(
      (var.database_access.engine == "rds_postgresql" && can(regex("^postgres[0-9]{2}$", var.database_access.parameter_group_family))) ||
    (var.database_access.engine == "aurora_postgresql" && can(regex("^aurora-postgresql[0-9]{2}$", var.database_access.parameter_group_family))), false)
    error_message = "The reviewed PostgreSQL parameter family must match the selected RDS or Aurora engine."
  }

  validation {
    condition     = var.database_access == null
    error_message = "M2a draft only. database_access must remain null pending authorization."
  }
  validation {
    condition     = var.database_access == null ? true : try(local.selection_bound && (var.database_access.engine == local.selection_v1.or["relational_database"]), false)
    error_message = "Require compatible scoped settings for database_access."
  }
}

module "database_access" {
  source   = "../../../../modules/database_access"
  for_each = var.database_access == null ? {} : { candidate = var.database_access }

  expected_scope                     = { environment = var.scope.environment, partition = var.scope.partition, region = var.scope.region, account_id = var.scope.account_id }
  name_prefix                        = "${var.scope.project}-${var.scope.environment}"
  engine                             = each.value.engine
  parameter_group_family             = each.value.parameter_group_family
  vpc_id                             = try(var.database_network_reference.vpc_id, null)
  database_subnet_ids                = local.database_subnet_ids
  database_subnet_azs                = local.database_subnet_azs
  approved_source_security_group_ids = local.database_sources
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

locals {
  db_request = try(var.configuration.rds_postgres, null)
  # Keep the submitted list until duplicate detection, before the child converts it to a set.
  aurora_placement_valid = try(
    local.db_request.engine == "aurora" && local.db_request.multi_az == false &&
    length(local.db_request.aurora.instance_names) > 0 &&
    alltrue([for name in local.db_request.aurora.instance_names : trimspace(name) != ""]) &&
    length(distinct(local.db_request.aurora.instance_names)) == length(local.db_request.aurora.instance_names) &&
    toset(keys(local.db_request.aurora.instance_azs)) == toset(local.db_request.aurora.instance_names) &&
    alltrue([for az in values(local.db_request.aurora.instance_azs) : contains(values(local.database_subnet_azs), az)]) &&
    (var.scope.environment == "prod" && length(distinct(values(local.db_request.aurora.instance_azs))) == 2) &&
    floor(local.db_request.aurora.backup_retention_days) == local.db_request.aurora.backup_retention_days &&
  local.db_request.aurora.backup_retention_days >= 1 && local.db_request.aurora.backup_retention_days <= 35, false)

  database_configuration_candidate = local.db_request == null ? null : merge(local.db_request, {
    engine               = local.selection_legacy.database_engine
    subnet_group         = try(module.database_access["candidate"].db_subnet_group_name, null)
    security_group_ids   = try([module.database_access["candidate"].security_group_id], null)
    parameter_group_name = try(module.database_access["candidate"].parameter_group_name, null)
    storage_key_arn      = try(var.database_key_ref.keys["data"].key_arn, null)
    secret_key_arn       = try(var.database_key_ref.keys["security"].key_arn, null)
  })

  complete_database_ref = try(
    trimspace(module.rds_postgres.database_ref.db_identifier) != "" &&
    trimspace(module.rds_postgres.database_ref.engine) != "" &&
    trimspace(module.rds_postgres.database_ref.endpoint) != "" &&
    module.rds_postgres.database_ref.port != null &&
    trimspace(module.rds_postgres.database_ref.master_secret_arn) != "",
    false
  ) ? module.rds_postgres.database_ref : null
  complete_backup_target_ref = try(
    trimspace(module.rds_postgres.backup_target_ref.resource_arn) != "" &&
    trimspace(module.rds_postgres.backup_target_ref.backup_mode) != "",
    false
  ) ? module.rds_postgres.backup_target_ref : null
}

output "database_boundary_reference_candidate" {
  value = var.database_access == null ? null : merge(module.database_access["candidate"].boundary_reference, {
    schema_version = 1
    status         = "BLOCKED"
    scope          = var.scope
  })
}

output "database_connection_candidate" {
  value = {
    schema_version       = 1
    status               = "BLOCKED"
    scope                = var.scope
    boundary             = try(module.database_access["candidate"].boundary_reference, null)
    database             = local.complete_database_ref
    identity             = module.rds_postgres.database_identity_candidate
    backup_target        = local.complete_backup_target_ref
    activation_permitted = false
  }
}

output "prod_database_operating_target" {
  description = "Review target only. No database, backup window, or log export is activated by this output."
  value = {
    engine_major                          = 16
    instance_class                        = "db.r6g.large"
    backup_retention_period               = 35
    backup_window_utc                     = "04:00-04:30"
    database_insights_mode                = "standard"
    performance_insights_enabled          = true
    performance_insights_retention_period = 7
    enabled_cloudwatch_logs_exports       = ["postgresql"]
    additional_static_parameters          = { log_min_duration_statement = "1000", log_statement = "none" }
    activation_permitted                  = false
  }
}
