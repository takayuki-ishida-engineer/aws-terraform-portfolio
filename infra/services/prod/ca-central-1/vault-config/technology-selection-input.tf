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
    var.selection_receipt_candidate.edge == "E106" &&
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

variable "vendor_credential_route_context" {
  type = object({
    appdynamics_route      = optional(string)
    as_of_utc              = optional(string)
    pagerduty_alertmanager = optional(bool, false)
    sumologic_collector    = optional(bool, false)
    solarwinds_hybrid      = optional(bool, false)
  })
  default = null
  validation {
    condition = var.vendor_credential_route_context == null ? true : try(
      local.selection_bound &&
      (var.vendor_credential_route_context.appdynamics_route == null ? true : (
        local.selection_functions.apm_appdynamics && var.vendor_credential_route_context.appdynamics_route == "otig_gateway"
      )) &&
      (var.vendor_credential_route_context.as_of_utc == null ? true : (
        endswith(var.vendor_credential_route_context.as_of_utc, "Z") && can(timecmp(var.vendor_credential_route_context.as_of_utc, "2027-04-01T00:00:00Z"))
      )) &&
      (!var.vendor_credential_route_context.pagerduty_alertmanager || local.selection_functions.pagerduty) &&
      (!var.vendor_credential_route_context.sumologic_collector || local.selection_functions.siem_sumo) &&
      (!var.vendor_credential_route_context.solarwinds_hybrid || local.selection_functions.solarwinds), false
    )
    error_message = "Require compatible scoped route assertions. The DEV-only OTIS direct route is not valid in PROD."
  }
}

locals {
  credential_catalog = jsondecode(file("${path.module}/../../../../../kubernetes/gitops/alternatives/credential-delivery/vendor-csi-sync.parameters.json"))
  credential_routes = !local.selection_bound ? tomap({}) : tomap({
    datadog-agent        = local.selection_functions.apm_datadog
    datadog-operator     = local.selection_functions.apm_datadog
    datadog-relay        = local.selection_functions.apm_datadog
    dynatrace            = local.selection_functions.apm_dynatrace
    newrelic             = local.selection_functions.apm_newrelic
    splunk-observability = local.selection_functions.apm_splunk_observability
    appdynamics-otis     = false # DEV-only OTIS direct route
    pagerduty            = local.selection_functions.pagerduty && try(var.vendor_credential_route_context.pagerduty_alertmanager, false)
  })
}

output "effective_selection_candidate" {
  precondition {
    condition = var.technology_selection_reference == null ? true : try(
      local.w1_expected_scope.project == var.project &&
      local.w1_expected_scope.environment == local.environment, false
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
      vault               = !local.selection_bound ? "SELECTION_REQUIRED" : (!(local.selection_functions.app_secrets_vault) ? "NOT_SELECTED" : (var.vault_platform_config != null ? "BOUND_OFFLINE" : "INPUT_REQUIRED"))
      database_mount      = !local.selection_bound ? "SELECTION_REQUIRED" : (!(local.selection_functions.vault_dynamic_credentials) ? "NOT_SELECTED" : (try(var.vault_platform_config.database_mount_enabled, false) ? "BOUND_OFFLINE" : "INPUT_REQUIRED"))
      database_roles      = !local.selection_bound ? "SELECTION_REQUIRED" : (!(local.selection_functions.vault_dynamic_credentials) ? "NOT_SELECTED" : (try(length(var.vault_platform_config.database_secrets.roles) > 0, false) ? "BOUND_OFFLINE" : "INPUT_REQUIRED"))
      vendor              = !local.selection_bound ? "SELECTION_REQUIRED" : (!(local.selection_functions.app_secrets_vault && anytrue(values(local.credential_routes))) ? "NOT_SELECTED" : (try(length(var.vault_platform_config.vendor_credentials) > 0, false) ? "BOUND_OFFLINE" : "INPUT_REQUIRED"))
      service_credentials = "INDEPENDENT_CONTEXT"
    }
    blockers = sort(distinct(compact([
      "B10_TRUSTED_SELECTION_PENDING",
      "Q3_ACTIVATION_PENDING",
      try(local.selection_functions.pagerduty, false) ? "EVENT_ROUTE_OWNERSHIP_PENDING" : null,
      try(local.selection_functions.siem_sumo, false) ? "SUMO_PLACEMENT_PENDING" : null,
      try(local.selection_functions.solarwinds, false) ? "SOLARWINDS_PLACEMENT_PENDING" : null,
      try(local.selection_functions.apm_appdynamics, false) ? "APPDYNAMICS_ROUTE_EVIDENCE_PENDING" : null,
      try(anytrue(values(local.credential_routes)), false) ? "VENDOR_CREDENTIAL_RECEIPT_PENDING" : null,
    ])))
  }
  precondition {
    condition     = var.vault_platform_config == null ? true : try(local.selection_bound && (local.selection_functions.app_secrets_vault && (!var.vault_platform_config.database_mount_enabled || local.selection_functions.vault_dynamic_credentials) && (var.vault_platform_config.database_secrets == null || (var.vault_platform_config.database_mount_enabled && local.selection_functions.vault_dynamic_credentials)) && local.credential_catalog.schema_version == 2 && alltrue([for purpose, entry in var.vault_platform_config.vendor_credentials : local.credential_routes[purpose] && local.credential_catalog.entries[purpose].identity_purpose == purpose && length(local.credential_catalog.entries[purpose].keys) > 0 && local.credential_catalog.entries[purpose].namespace != null && entry.namespace == replace(local.credential_catalog.entries[purpose].namespace, "$${project}", var.project)])), false)
    error_message = "Require compatible scoped settings for vault_platform_config."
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
    edge                 = "E106"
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
