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

module "selection_binding" {
  count               = local.w1_expected_scope == null ? 0 : 1
  source              = "../../../../modules/technology_selection_binding"
  expected_scope      = local.w1_expected_scope
  selection_reference = var.technology_selection_reference
}

locals {
  selection_functions = local.w1_expected_scope == null ? tomap({}) : module.selection_binding[0].functions
  selection_legacy    = local.w1_expected_scope == null ? null : module.selection_binding[0].legacy
  selection_bound     = var.technology_selection_reference != null && local.prod_receipt_matches
  selection_v1        = try(module.selection_binding[0].reference.selection, null)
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

locals {
  prod_receipt_matches = try(
    local.w1_expected_scope != null &&
    var.technology_selection_reference.cloud_provider == "aws" &&
    var.technology_selection_reference.scope == local.w1_expected_scope &&
    var.technology_selection_reference.selection.environment == "prod" &&
    var.selection_receipt_candidate.edge == "E105" &&
    can(regex("^[a-f0-9]{40}$", var.selection_receipt_candidate.producer_commit)) &&
    can(regex("^[a-f0-9]{40}$", var.selection_receipt_candidate.producer_tree)) &&
    var.selection_receipt_candidate.selection_sha256 == var.technology_selection_reference.selection.sha256 &&
    var.selection_receipt_candidate.payload_sha256 == sha256(jsonencode(var.technology_selection_reference)) &&
    can(regex("^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z$", var.selection_receipt_candidate.expires_at)) &&
    timecmp(plantimestamp(), var.selection_receipt_candidate.expires_at) < 0, false
  )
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
      subscriber        = !local.selection_bound ? "SELECTION_REQUIRED" : (!(local.selection_functions.siem_splunk || local.selection_functions.siem_elastic) ? "NOT_SELECTED" : (try(var.configuration.security_lake.subscriber, null) != null ? "BOUND_OFFLINE" : "INPUT_REQUIRED"))
      solarwinds_config = !local.selection_bound ? "SELECTION_REQUIRED" : (!(local.selection_functions.solarwinds) ? "NOT_SELECTED" : (try(contains(["create", "existing"], var.operator_inputs.service_modes["config"]), false) ? "BOUND_OFFLINE" : "BLOCKED_CONTEXT"))
      audit             = "INDEPENDENT_CONTEXT"
      pki               = "INDEPENDENT_CONTEXT"
      native_lake       = "INDEPENDENT_CONTEXT"
      config            = "INDEPENDENT_CONTEXT"
    }
    blockers = sort(distinct(compact([
      "B10_TRUSTED_SELECTION_PENDING",
      "Q3_ACTIVATION_PENDING",
      try(local.selection_functions.solarwinds, false) ? "SOLARWINDS_IAM_HYBRID_PENDING" : null,
      try(local.selection_functions.solarwinds && !try(contains(["create", "existing"], var.operator_inputs.service_modes["config"]), false), false) ? "CONFIG_CONTEXT_REQUIRED" : null,
    ])))
  }
  precondition {
    condition     = try(var.configuration.security_lake.subscriber, null) == null ? true : try(local.selection_bound && ((local.selection_functions.siem_elastic && var.configuration.security_lake.subscriber.vendor == "elastic_security") || (local.selection_functions.siem_splunk && var.configuration.security_lake.subscriber.vendor == "splunk_enterprise_security")), false)
    error_message = "Require compatible scoped settings for subscriber."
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
    edge                 = "E105"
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
