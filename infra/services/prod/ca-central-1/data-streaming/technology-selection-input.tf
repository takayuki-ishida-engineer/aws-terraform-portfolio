# Independent recipient configuration. Only the protected host can establish provenance.
# No scope or reference is inferred from the sender or a default AWS context.
variable "w1_consumer_scope" {
  type    = object({ project = string, account_id = string })
  default = null
  validation {
    condition = var.w1_consumer_scope == null ? true : try(
      can(regex("^[a-z]([a-z0-9-]{0,8}[a-z0-9])?$", var.w1_consumer_scope.project)) &&
      !can(regex("aws|amazon|cognito", var.w1_consumer_scope.project)) &&
      can(regex("^[0-9]{12}$", var.w1_consumer_scope.account_id)) &&
      var.w1_consumer_scope.account_id != "000000000000", false
    )
    error_message = "Use the independently reviewed recipient project and nonzero account ID."
  }
}

locals {
  w1_expected_scope = var.w1_consumer_scope == null ? null : {
    project     = var.w1_consumer_scope.project
    account_id  = var.w1_consumer_scope.account_id
    environment = "prod"
    partition   = "aws"
    region      = "ca-central-1"
  }
}

variable "technology_selection_reference" {
  type = object({
    cloud_provider = string
    scope          = object({ project = string, environment = string, partition = string, account_id = string, region = string })
    selection      = object({ interface_version = number, environment = string, or = map(string), and = map(bool), optional = map(bool), sha256 = string })
  })
  default = null
}

variable "selection_receipt_candidate" {
  type = object({
    edge             = string
    producer_commit  = string
    producer_tree    = string
    selection_sha256 = string
    payload_sha256   = string
    expires_at       = string
  })
  default = null
}

module "selection_binding" {
  count               = local.w1_expected_scope == null ? 0 : 1
  source              = "../../../../modules/technology_selection_binding"
  expected_scope      = local.w1_expected_scope
  selection_reference = var.technology_selection_reference
}

locals {
  prod_receipt_matches = try(
    local.w1_expected_scope != null &&
    var.technology_selection_reference.cloud_provider == "aws" &&
    var.technology_selection_reference.scope == local.w1_expected_scope &&
    var.technology_selection_reference.selection.environment == "prod" &&
    var.selection_receipt_candidate.edge == "E094" &&
    can(regex("^[a-f0-9]{40}$", var.selection_receipt_candidate.producer_commit)) &&
    can(regex("^[a-f0-9]{40}$", var.selection_receipt_candidate.producer_tree)) &&
    var.selection_receipt_candidate.selection_sha256 == var.technology_selection_reference.selection.sha256 &&
    var.selection_receipt_candidate.payload_sha256 == sha256(jsonencode(var.technology_selection_reference)) &&
    can(regex("^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z$", var.selection_receipt_candidate.expires_at)) &&
    timecmp(plantimestamp(), var.selection_receipt_candidate.expires_at) < 0, false
  )
}

locals {
  selection_functions = local.w1_expected_scope == null ? tomap({}) : module.selection_binding[0].functions
  selection_legacy    = local.w1_expected_scope == null ? null : module.selection_binding[0].legacy
  selection_bound     = var.technology_selection_reference != null && local.prod_receipt_matches
  selection_v1        = try(module.selection_binding[0].reference.selection, null)
}

output "effective_selection_candidate" {
  precondition {
    condition = var.technology_selection_reference == null ? true : try(
      (var.scope) == local.w1_expected_scope, false
    )
    error_message = "The independent W1 recipient scope must also match the final business root scope."
  }
  precondition {
    condition = (
      var.technology_selection_reference == null ?
      var.selection_receipt_candidate == null : local.prod_receipt_matches
    )
    error_message = "Selection and scoped receipt must be supplied as one reviewed generation."
  }
  value = {
    schema_version       = 1
    status               = "BLOCKED"
    activation_permitted = false
    reference            = try(module.selection_binding[0].reference, null)
    functions            = local.selection_functions
    legacy               = local.selection_legacy
    input_status = {
      managed         = !local.selection_bound ? "SELECTION_REQUIRED" : (!(local.selection_functions.stream_msk) ? "NOT_SELECTED" : (var.streaming_design != null || (try(var.configuration.msk_cluster, null) != null || try(var.configuration.msk_connect, null) != null || try(var.configuration.flink_application, null) != null || try(var.configuration.firehose_stream, null) != null) ? "BOUND_OFFLINE" : "INPUT_REQUIRED"))
      strimzi         = !local.selection_bound ? "SELECTION_REQUIRED" : (!(local.selection_functions.stream_strimzi) ? "NOT_SELECTED" : (var.self_managed_kafka != null ? "BOUND_OFFLINE" : "INPUT_REQUIRED"))
      downstream      = !local.selection_bound ? "SELECTION_REQUIRED" : (!(local.selection_functions.stream_strimzi) ? "NOT_SELECTED" : (true ? "BLOCKED_CONTEXT" : "INPUT_REQUIRED"))
      schema_registry = "INDEPENDENT_CONTEXT"
    }
    blockers = sort(distinct(compact([
      "B10_TRUSTED_SELECTION_PENDING",
      "Q3_ACTIVATION_PENDING",
      try(local.selection_functions.stream_strimzi, false) ? "STRIMZI_MTLS_DOWNSTREAM_ARTIFACT_PENDING" : null,
    ])))
  }
  precondition {
    condition     = (try(var.configuration.msk_cluster, null) != null || try(var.configuration.msk_connect, null) != null || try(var.configuration.flink_application, null) != null || try(var.configuration.firehose_stream, null) != null) ? try(local.selection_bound && local.selection_functions.stream_msk, false) : true
    error_message = "Require compatible scoped settings for managed_streaming."
  }
  precondition {
    condition     = var.streaming_design == null ? true : try(local.selection_bound && (local.selection_functions.stream_msk), false)
    error_message = "Require compatible scoped settings for streaming_design."
  }
  precondition {
    condition     = var.self_managed_kafka == null ? true : try(local.selection_bound && (local.selection_functions.stream_strimzi && jsonencode(var.self_managed_kafka.selection_reference) == jsonencode(local.selection_v1) && var.streaming_design == null && !(try(var.configuration.msk_cluster, null) != null || try(var.configuration.msk_connect, null) != null || try(var.configuration.flink_application, null) != null || try(var.configuration.firehose_stream, null) != null)), false)
    error_message = "Require compatible scoped settings for self_managed_kafka."
  }
}

output "w1_selection_boundary_candidate" {
  precondition {
    condition = (
      var.technology_selection_reference == null ?
      var.selection_receipt_candidate == null : local.prod_receipt_matches
    )
    error_message = "Require both scoped inputs of the same reviewed candidate generation, or neither."
  }
  value = {
    schema_version       = 1
    edge                 = "E094"
    status               = "BLOCKED"
    activation_permitted = false
    business_evaluated   = false
    formal_receipt       = false
    pair_status          = local.prod_receipt_matches ? "OFFLINE_CANDIDATE_ONLY" : "UNBOUND"
    reference            = local.w1_expected_scope == null ? null : module.selection_binding[0].reference
    functions            = local.w1_expected_scope == null ? tomap({}) : module.selection_binding[0].functions
    legacy               = local.w1_expected_scope == null ? null : module.selection_binding[0].legacy
    blockers             = ["BUSINESS_WAVE_NOT_EVALUATED", "B10_TRUSTED_SELECTION_PENDING", "Q3_ACTIVATION_PENDING"]
  }
}
