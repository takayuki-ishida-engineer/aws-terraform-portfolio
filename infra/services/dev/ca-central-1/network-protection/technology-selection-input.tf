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
      saas = !local.selection_bound ? "SELECTION_REQUIRED" : (!((!local.selection_functions.apm_cloudwatch || local.selection_functions.logs_splunk || local.selection_functions.siem_splunk || local.selection_functions.siem_elastic || local.selection_functions.siem_sumo || local.selection_functions.siem_datadog || local.selection_functions.registry_artifactory_app || local.selection_functions.pagerduty || local.selection_functions.bmc_helix || local.selection_functions.solarwinds) || var.saas_egress_contract != null) ? "NOT_SELECTED" : (var.saas_egress_contract != null ? "BOUND_OFFLINE" : "INPUT_REQUIRED"))
      firewall = "INDEPENDENT_CONTEXT"
    }
    blockers = sort(distinct(compact([
      "B10_TRUSTED_SELECTION_PENDING",
      "Q3_ACTIVATION_PENDING",
      try(!local.selection_functions.apm_cloudwatch || local.selection_functions.logs_splunk || local.selection_functions.siem_splunk || local.selection_functions.siem_elastic || local.selection_functions.siem_sumo || local.selection_functions.siem_datadog || local.selection_functions.registry_artifactory_app || local.selection_functions.pagerduty || local.selection_functions.bmc_helix || local.selection_functions.solarwinds, false) ? "O23_FIREWALL_READBACK_PENDING" : null,
    ])))
  }
  precondition {
    condition = var.saas_egress_contract == null ? true : try(local.selection_bound && (jsonencode(var.saas_egress_contract.selection_reference) == jsonencode(local.selection_v1)), false)
    error_message = "Require compatible scoped settings for saas_egress_contract."
  }
}
