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
      managed = !local.selection_bound ? "SELECTION_REQUIRED" : (!(local.selection_functions.stream_msk) ? "NOT_SELECTED" : (var.streaming_design != null || (try(var.configuration.msk_cluster,null) != null || try(var.configuration.msk_connect,null) != null || try(var.configuration.flink_application,null) != null || try(var.configuration.firehose_stream,null) != null) ? "BOUND_OFFLINE" : "INPUT_REQUIRED"))
      strimzi = !local.selection_bound ? "SELECTION_REQUIRED" : (!(local.selection_functions.stream_strimzi) ? "NOT_SELECTED" : (var.self_managed_kafka != null ? "BOUND_OFFLINE" : "INPUT_REQUIRED"))
      downstream = !local.selection_bound ? "SELECTION_REQUIRED" : (!(local.selection_functions.stream_strimzi) ? "NOT_SELECTED" : (true ? "BLOCKED_CONTEXT" : "INPUT_REQUIRED"))
      schema_registry = "INDEPENDENT_CONTEXT"
    }
    blockers = sort(distinct(compact([
      "B10_TRUSTED_SELECTION_PENDING",
      "Q3_ACTIVATION_PENDING",
      try(local.selection_functions.stream_strimzi, false) ? "STRIMZI_MTLS_DOWNSTREAM_ARTIFACT_PENDING" : null,
    ])))
  }
  precondition {
    condition = (try(var.configuration.msk_cluster,null) != null || try(var.configuration.msk_connect,null) != null || try(var.configuration.flink_application,null) != null || try(var.configuration.firehose_stream,null) != null) ? try(local.selection_bound && local.selection_functions.stream_msk,false) : true
    error_message = "Require compatible scoped settings for managed_streaming."
  }
  precondition {
    condition = var.streaming_design == null ? true : try(local.selection_bound && (local.selection_functions.stream_msk), false)
    error_message = "Require compatible scoped settings for streaming_design."
  }
  precondition {
    condition = var.self_managed_kafka == null ? true : try(local.selection_bound && (local.selection_functions.stream_strimzi && jsonencode(var.self_managed_kafka.selection_reference) == jsonencode(local.selection_v1) && var.streaming_design == null && !(try(var.configuration.msk_cluster,null) != null || try(var.configuration.msk_connect,null) != null || try(var.configuration.flink_application,null) != null || try(var.configuration.firehose_stream,null) != null)), false)
    error_message = "Require compatible scoped settings for self_managed_kafka."
  }
}
