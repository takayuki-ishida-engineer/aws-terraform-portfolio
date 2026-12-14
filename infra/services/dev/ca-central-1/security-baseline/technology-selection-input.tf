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


output "effective_selection_candidate" {
  value = {
    schema_version = 1
    status = "BLOCKED"
    activation_permitted = false
    reference = module.selection_binding.reference
    functions = local.selection_functions
    legacy = local.selection_legacy
    input_status = {
      subscriber = !local.selection_bound ? "SELECTION_REQUIRED" : (!(local.selection_functions.siem_splunk || local.selection_functions.siem_elastic) ? "NOT_SELECTED" : (try(var.configuration.security_lake.subscriber,null) != null ? "BOUND_OFFLINE" : "INPUT_REQUIRED"))
      solarwinds_config = !local.selection_bound ? "SELECTION_REQUIRED" : (!(local.selection_functions.solarwinds) ? "NOT_SELECTED" : (try(contains(["create","existing"],var.operator_inputs.service_modes["config"]),false) ? "BOUND_OFFLINE" : "BLOCKED_CONTEXT"))
      audit = "INDEPENDENT_CONTEXT"
      pki = "INDEPENDENT_CONTEXT"
      native_lake = "INDEPENDENT_CONTEXT"
      config = "INDEPENDENT_CONTEXT"
    }
    blockers = sort(distinct(compact([
      "B10_TRUSTED_SELECTION_PENDING",
      "Q3_ACTIVATION_PENDING",
      try(local.selection_functions.solarwinds, false) ? "SOLARWINDS_IAM_HYBRID_PENDING" : null,
      try(local.selection_functions.solarwinds && !try(contains(["create","existing"],var.operator_inputs.service_modes["config"]),false), false) ? "CONFIG_CONTEXT_REQUIRED" : null,
    ])))
  }
  precondition {
    condition = try(var.configuration.security_lake.subscriber,null) == null ? true : try(local.selection_bound && ((local.selection_functions.siem_elastic && var.configuration.security_lake.subscriber.vendor == "elastic_security") || (local.selection_functions.siem_splunk && var.configuration.security_lake.subscriber.vendor == "splunk_enterprise_security")),false)
    error_message = "Require compatible scoped settings for subscriber."
  }
}
