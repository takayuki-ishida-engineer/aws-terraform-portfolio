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
  expected_scope      = {project=var.project, environment=local.environment, partition="aws", region=local.region, account_id=var.aws_account_id}
  selection_reference = var.technology_selection_reference
}

locals {
  selection_functions = module.selection_binding.functions
  selection_legacy    = module.selection_binding.legacy
  selection_bound     = var.technology_selection_reference != null
  selection_v1        = try(module.selection_binding.reference.selection, null)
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
      database = !local.selection_bound ? "SELECTION_REQUIRED" : (!(true) ? "NOT_SELECTED" : (var.database_egress_reference != null ? "BOUND_OFFLINE" : "INPUT_REQUIRED"))
      streaming = !local.selection_bound ? "SELECTION_REQUIRED" : (!(local.selection_functions.stream_msk) ? "NOT_SELECTED" : (var.streaming_egress_reference != null ? "BOUND_OFFLINE" : "INPUT_REQUIRED"))
      ai = !local.selection_bound ? "SELECTION_REQUIRED" : (!(local.selection_functions.ai_aoss) ? "NOT_SELECTED" : (try(var.search_egress_reference.boundaries["ai-vector"],null) != null ? "BOUND_OFFLINE" : "INPUT_REQUIRED"))
      a4 = "INDEPENDENT_CONTEXT"
      warehouse = "INDEPENDENT_CONTEXT"
    }
    blockers = sort(distinct(compact([
      "B10_TRUSTED_SELECTION_PENDING",
      "Q3_ACTIVATION_PENDING",

    ])))
  }
  precondition {
    condition = var.database_egress_reference == null ? true : try(local.selection_bound && (var.database_egress_reference.engine == local.selection_v1.or["relational_database"]), false)
    error_message = "Require compatible scoped settings for database_egress_reference."
  }
  precondition {
    condition = var.streaming_egress_reference == null ? true : try(local.selection_bound && (local.selection_functions.stream_msk), false)
    error_message = "Require compatible scoped settings for streaming_egress_reference."
  }
  precondition {
    condition = var.search_egress_reference == null ? true : try(!contains(keys(var.search_egress_reference.boundaries),"ai-vector") || (local.selection_bound ? local.selection_functions.ai_aoss : false),false)
    error_message = "Require compatible scoped settings for search_egress_reference."
  }
}
