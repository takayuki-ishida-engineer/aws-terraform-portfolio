variable "technology_selection_reference" {
  type = object({
    cloud_provider = string
    scope = object({project=string,environment=string,partition=string,account_id=string,region=string})
    selection = object({interface_version=number,environment=string,or=map(string),and=map(bool),optional=map(bool),sha256=string})
  })
  default = null
}

module "selection_binding" {
  source              = "../../../../modules/technology_selection_binding"
  expected_scope      = var.scope
  selection_reference = var.technology_selection_reference
}

locals {
  selection_functions = module.selection_binding.functions
  selection_legacy    = module.selection_binding.legacy
  selection_bound     = var.technology_selection_reference != null
  selection_v1        = try(module.selection_binding.reference.selection, null)
}

variable "legacy_database_engine" {
  type = string
  default = null
  validation {
    condition = var.legacy_database_engine == null ? true : try(local.selection_bound && contains(["rds","aurora"],var.legacy_database_engine) && var.legacy_database_engine == local.selection_legacy.database_engine,false)
    error_message = "Legacy engine must match the resolved relational database."
  }
}
output "effective_selection_candidate" {
  value = {
    schema_version = 1
    status = "BLOCKED"
    activation_permitted = false
    reference = module.selection_binding.reference
    functions = local.selection_functions
    legacy = local.selection_legacy
    input_status = {
      database = !local.selection_bound ? "SELECTION_REQUIRED" : (!(true) ? "NOT_SELECTED" : (try(var.configuration.rds_postgres,null) != null ? "BOUND_OFFLINE" : "INPUT_REQUIRED"))
      access = !local.selection_bound ? "SELECTION_REQUIRED" : (!(true) ? "NOT_SELECTED" : (var.database_access != null ? "BOUND_OFFLINE" : "INPUT_REQUIRED"))
    }
    blockers = sort(distinct(compact([
      "B10_TRUSTED_SELECTION_PENDING",
      "Q3_ACTIVATION_PENDING",
      "DATABASE_TRANSITION_APPROVAL_PENDING",
    ])))
  }
  precondition {
    condition = try(var.configuration.rds_postgres,null) == null ? true : try(local.selection_bound && var.configuration.rds_postgres.engine == local.selection_legacy.database_engine,false)
    error_message = "Require compatible scoped settings for rds_postgres."
  }
  precondition {
    condition = var.database_access == null ? true : try(local.selection_bound && (var.database_access.engine == local.selection_v1.or["relational_database"]), false)
    error_message = "Require compatible scoped settings for database_access."
  }
  precondition {
    condition = var.legacy_database_engine == null ? true : try(local.selection_bound && (var.legacy_database_engine == local.selection_legacy.database_engine), false)
    error_message = "Require compatible scoped settings for legacy_database_engine."
  }
}
