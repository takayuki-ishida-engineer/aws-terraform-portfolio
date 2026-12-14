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

variable "legacy_data_opensearch" {
  type = bool
  default = null
  validation {
    condition = var.legacy_data_opensearch != false || !(var.data_search_domain != null || try(var.configuration.opensearch,null) != null)
    error_message = "An explicitly disabled A4 flag conflicts with a domain request."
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
      ai_search_collection = !local.selection_bound ? "SELECTION_REQUIRED" : (!(local.selection_functions.ai_aoss) ? "NOT_SELECTED" : (var.ai_search_collection != null ? "BOUND_OFFLINE" : "INPUT_REQUIRED"))
      a4 = var.legacy_data_opensearch == null ? "INDEPENDENT_CONTEXT" : (!var.legacy_data_opensearch ? "NOT_SELECTED" : ((var.data_search_domain != null || try(var.configuration.opensearch,null) != null) ? "BOUND_OFFLINE" : "INPUT_REQUIRED"))
      warehouse = "INDEPENDENT_CONTEXT"
    }
    blockers = sort(distinct(compact([
      "B10_TRUSTED_SELECTION_PENDING",
      "Q3_ACTIVATION_PENDING",

    ])))
  }
  precondition {
    condition = var.ai_search_collection == null ? true : try(local.selection_bound && (local.selection_functions.ai_aoss), false)
    error_message = "Require compatible scoped settings for ai_search_collection."
  }
  precondition {
    condition = var.legacy_data_opensearch != false || !(var.data_search_domain != null || try(var.configuration.opensearch,null) != null)
    error_message = "Require compatible scoped settings for legacy_data_opensearch."
  }
}
