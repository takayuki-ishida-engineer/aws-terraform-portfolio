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
  expected_scope      = {project=var.project, environment=local.environment, partition="aws", region="ca-central-1", account_id=var.selection_account_id}
  selection_reference = var.technology_selection_reference
}

locals {
  selection_functions = module.selection_binding.functions
  selection_legacy    = module.selection_binding.legacy
  selection_bound     = var.technology_selection_reference != null
  selection_v1        = try(module.selection_binding.reference.selection, null)
}

variable "selection_account_id" {
  type = string
  default = null
  validation {
    condition = var.selection_account_id == null ? true : can(regex("^[0-9]{12}$", var.selection_account_id))
    error_message = "Supply a twelve-digit independent AWS account."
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
      repositories = !local.selection_bound ? "SELECTION_REQUIRED" : (!(local.selection_functions.registry_artifactory_app) ? "NOT_SELECTED" : (var.artifactory_repositories != null ? "BOUND_OFFLINE" : "INPUT_REQUIRED"))
      oidc = !local.selection_bound ? "SELECTION_REQUIRED" : (!(local.selection_functions.registry_artifactory_app) ? "NOT_SELECTED" : (var.artifactory_oidc != null ? "BOUND_OFFLINE" : "INPUT_REQUIRED"))
    }
    blockers = sort(distinct(compact([
      "B10_TRUSTED_SELECTION_PENDING",
      "Q3_ACTIVATION_PENDING",
      try(local.selection_functions.registry_artifactory_app, false) ? "O23_FIREWALL_READBACK_PENDING" : null,
    ])))
  }
  precondition {
    condition = var.artifactory_repositories == null ? true : try(local.selection_bound && (local.selection_functions.registry_artifactory_app), false)
    error_message = "Require compatible scoped settings for artifactory_repositories."
  }
  precondition {
    condition = var.artifactory_oidc == null ? true : try(local.selection_bound && (local.selection_functions.registry_artifactory_app && var.artifactory_repositories != null), false)
    error_message = "Require compatible scoped settings for artifactory_oidc."
  }
  precondition {
    condition = var.technology_selection_reference == null || var.selection_account_id != null
    error_message = "Require compatible scoped settings for technology_selection_reference."
  }
}
