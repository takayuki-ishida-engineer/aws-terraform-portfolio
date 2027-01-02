# Aurora PostgreSQL of this root. The older configuration input is not connected, because its
# module accepts only the synthetic account.
#
# Order of use (separate authorized actions, none of them is taken here):
#   1. database subnets, access group (database-access.tf), keys and the version readback
#   2. this file, then the readback of TLS, encryption, zones and the managed secret
#   3. roles and rights with data/postgres-bootstrap by one operator. On hold until the route to
#      port 5432 is decided (docs/data-services.md, "Who changes what")
#   4. backup owner: the plan of the backup root with the same number of days

variable "postgres_design" {
  description = "Reviewed inputs of the database cluster."
  type = object({
    engine_version = string
    database_name  = string
    keys           = object({ data = string, secret = string, logs = string })
    network        = object({ subnet_group_name = string, security_group_id = string })
    instances      = map(object({ instance_class = string, availability_zone = string, promotion_tier = number }))
    backup         = object({ owner = string, retention_days = number })
    diagnosis      = optional(object({ slow_statement_ms = optional(number, 1000), insights_days = optional(number, 7), log_retention_days = optional(number, 365) }), {})
    boundary_arn   = string
  })
  default = null

  validation {
    condition     = var.postgres_design == null
    error_message = "M2a draft only. postgres_design must remain null pending authorization."
  }
  validation {
    condition     = var.postgres_design == null ? true : try(var.configuration, null) == null
    error_message = "One database per root: the fixture module and this file exclude each other."
  }
  validation {
    condition     = var.postgres_design == null ? true : try(local.selection_bound && local.selection_functions.database_aurora, false)
    error_message = "This cluster belongs to the Aurora PostgreSQL selection of this environment."
  }
}

module "postgres_cluster" {
  source   = "../../../../modules/postgres_cluster"
  for_each = var.postgres_design == null ? {} : { this = var.postgres_design }

  scope                    = module.context.scope
  engine_version           = each.value.engine_version
  database_name            = each.value.database_name
  keys                     = each.value.keys
  network                  = each.value.network
  instances                = each.value.instances
  backup                   = each.value.backup
  diagnosis                = each.value.diagnosis
  permissions_boundary_arn = each.value.boundary_arn
}

output "postgres_candidate" {
  description = "Configured database. No connection, failover or restore was tried."
  value = var.postgres_design == null ? null : {
    status               = "BLOCKED"
    activation_permitted = false
    cluster              = module.postgres_cluster["this"].cluster
    blockers             = ["VERSION_READBACK_PENDING", "ROLE_BOOTSTRAP_PENDING", "RESTORE_TEST_PENDING"]
  }
}

output "database_reference_candidate" {
  description = "Reference for two other roots: the backup target (backup root) and the resource ID of the IAM database sign-in (platform-addons root)."
  value = var.postgres_design == null ? null : {
    schema_version       = 1
    status               = "BLOCKED"
    scope                = module.context.scope
    activation_permitted = false
    backup_target        = { resource_arn = module.postgres_cluster["this"].cluster.arn, backup_mode = "native" }
    iam_auth_resource_id = module.postgres_cluster["this"].cluster.resource_id
  }
}
