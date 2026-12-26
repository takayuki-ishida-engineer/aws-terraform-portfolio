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
    var.selection_receipt_candidate.edge == "E100" &&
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

variable "legacy_observability_assertions" {
  type    = object({ profile = optional(string), amp = optional(bool) })
  default = null
  validation {
    condition = var.legacy_observability_assertions == null ? true : try(
      (var.legacy_observability_assertions.profile == null ? true : (
        local.selection_bound && local.selection_legacy.observability_profile_supported &&
        contains(["aws_native", "datadog"], var.legacy_observability_assertions.profile) &&
        var.legacy_observability_assertions.profile == local.selection_legacy.observability_profile
      )) &&
      (var.legacy_observability_assertions.amp == null ? true : (
        local.selection_bound && var.legacy_observability_assertions.amp == local.selection_legacy.observability_amp
      )), false
    )
    error_message = "Legacy assertions must match the supported scoped projection."
  }
}

locals {
  selection_topics        = flatten([for adapter in coalesce(var.event_integration_adapter, {}) : tolist(adapter.source_topic_arns)])
  selection_amp           = try(var.configuration.amp_workspace, null)
  selection_external_logs = try(var.log_stream_forwarder["logs"].destination == "splunk", false)
  selection_status = local.selection_bound ? tomap({
    cloudwatch_observability_addon = var.cloudwatch_observability_addon == null ? "INPUT_REQUIRED" : "BOUND_OFFLINE"
    apm                            = !local.selection_functions.apm_cloudwatch ? "NOT_SELECTED" : (var.cloudwatch_observability_addon == null ? "INPUT_REQUIRED" : "BOUND_OFFLINE")
    metrics                        = !local.selection_functions.metrics_amp ? "NOT_SELECTED" : (local.selection_amp == null && try(var.monitoring_design.metrics, null) == null ? "INPUT_REQUIRED" : "BOUND_OFFLINE")
    amp_ingest_identity            = !local.selection_functions.metrics_amp ? "NOT_SELECTED" : (local.o1_scraper == null || local.o1_scraper == "adot" ? "BLOCKED_CONTEXT" : var.amp_ingest_identity == null ? "INPUT_REQUIRED" : "BOUND_OFFLINE")
    amp_query_identity             = !(local.selection_functions.metrics_amp && local.selection_functions.grafana_self_managed) ? "NOT_SELECTED" : (var.amp_query_identity == null ? "INPUT_REQUIRED" : "BOUND_OFFLINE")
    visualization = local.selection_functions.grafana_managed ? (
      !local.o1_amp || local.o1_scraper == null ? "BLOCKED_CONTEXT" : var.managed_grafana == null ? "INPUT_REQUIRED" : "BOUND_OFFLINE"
    ) : (local.selection_functions.metrics_amp ? (var.amp_query_identity == null ? "INPUT_REQUIRED" : "BOUND_OFFLINE") : "INDEPENDENT_CONTEXT")
    log_analytics_collection = !local.selection_functions.logs_aoss ? "NOT_SELECTED" : (var.log_analytics_collection == null ? "INPUT_REQUIRED" : "BOUND_OFFLINE")
    log_stream_forwarder     = !(local.selection_functions.logs_aoss || local.selection_functions.logs_splunk) ? "NOT_SELECTED" : (var.log_stream_forwarder == null ? "INPUT_REQUIRED" : "BOUND_OFFLINE")
    pagerduty                = !local.selection_functions.pagerduty ? "NOT_SELECTED" : (try(var.event_integration_adapter.pagerduty, null) == null ? "INPUT_REQUIRED" : "BLOCKED_CONTEXT")
    helix                    = !local.selection_functions.bmc_helix ? "NOT_SELECTED" : (try(var.event_integration_adapter.helix, null) == null ? "INPUT_REQUIRED" : "BLOCKED_CONTEXT")
  }) : tomap({ for name in ["cloudwatch_observability_addon", "apm", "metrics", "amp_ingest_identity", "amp_query_identity", "visualization", "log_analytics_collection", "log_stream_forwarder", "pagerduty", "helix"] : name => "SELECTION_REQUIRED" })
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
    legacy               = local.selection_legacy
    functions            = local.selection_functions
    input_status         = merge(local.selection_status, { native_monitoring = "INDEPENDENT_CONTEXT" })
    blockers = !local.selection_bound ? ["B10_TRUSTED_SELECTION_PENDING", "Q3_ACTIVATION_PENDING", "SELECTION_REQUIRED"] : sort(distinct(compact([
      local.selection_legacy.observability_profile_supported ? null : "LEGACY_OBSERVABILITY_PROFILE_UNSUPPORTED",
      "B10_TRUSTED_SELECTION_PENDING",
      "Q3_ACTIVATION_PENDING",
      local.selection_functions.grafana_managed && local.selection_functions.metrics_prometheus ? "PRIVATE_PROMETHEUS_RECEIPT_PENDING" : null,
      local.o1_amp && local.o1_scraper != "prometheus" ? (local.o1_scraper == "adot" ? "ADOT_AMP_MANIFEST_AND_IDENTITY_PENDING" : "SCRAPER_REQUIRED") : null,
      (!local.selection_functions.apm_cloudwatch || local.selection_functions.logs_splunk || local.selection_functions.siem_splunk || local.selection_functions.siem_sumo || local.selection_functions.siem_datadog || local.selection_functions.pagerduty || local.selection_functions.solarwinds || local.selection_functions.bmc_helix) ? "O23_FIREWALL_READBACK_PENDING" : null,
      local.selection_functions.siem_splunk || local.selection_functions.siem_elastic || local.selection_functions.siem_sumo || local.selection_functions.siem_datadog ? "NATIVE_SIEM_ROUTE_PENDING" : null,
      local.selection_functions.pagerduty || local.selection_functions.bmc_helix ? "EVENT_ROUTE_OWNERSHIP_PENDING" : null,
      local.selection_external_logs ? "LOG_ROUTE_RECEIPT_PENDING" : null,
      local.selection_functions.logs_splunk ? "SPLUNK_HEC_INDEX_BINDING_PENDING" : null
    ])))
  }

  precondition {
    condition = var.legacy_observability_assertions == null ? true : try(
      (var.legacy_observability_assertions.profile == null ? true : (
        local.selection_bound && local.selection_legacy.observability_profile_supported &&
        contains(["aws_native", "datadog"], var.legacy_observability_assertions.profile) &&
        var.legacy_observability_assertions.profile == local.selection_legacy.observability_profile
      )) &&
      (var.legacy_observability_assertions.amp == null ? true : (
        local.selection_bound && var.legacy_observability_assertions.amp == local.selection_legacy.observability_amp
      )), false
    )
    error_message = "Legacy profile and AMP are assertions only."
  }
  precondition {
    condition = var.cloudwatch_observability_addon == null ? true : try(
      local.selection_bound &&
      jsonencode(var.cloudwatch_observability_addon.selection_reference) == jsonencode(local.selection_v1) &&
      var.cloudwatch_observability_addon.application_signals == local.selection_functions.apm_cloudwatch, false
    )
    error_message = "Require matching scoped cloudwatch_observability_addon selection and a supported purpose."
  }
  precondition {
    condition = var.amp_ingest_identity == null ? true : try(
      local.selection_bound &&
      jsonencode(var.amp_ingest_identity.selection_reference) == jsonencode(local.selection_v1) &&
      local.o1_amp && local.o1_scraper != null, false
    )
    error_message = "Require matching scoped amp_ingest_identity selection and a supported purpose."
  }
  precondition {
    condition = var.amp_query_identity == null ? true : try(
      local.selection_bound &&
      jsonencode(var.amp_query_identity.selection_reference) == jsonencode(local.selection_v1) &&
      local.selection_functions.metrics_amp && local.selection_functions.grafana_self_managed, false
    )
    error_message = "Require matching scoped amp_query_identity selection and a supported purpose."
  }
  precondition {
    condition = var.managed_grafana == null ? true : try(
      local.selection_bound &&
      jsonencode(var.managed_grafana.selection_reference) == jsonencode(local.selection_v1) &&
      local.selection_functions.grafana_managed && local.o1_scraper != null && var.amp_query_identity == null, false
    )
    error_message = "Require matching scoped managed_grafana selection and a supported purpose."
  }
  precondition {
    condition = var.log_stream_forwarder == null ? true : try(
      local.selection_bound &&
      length(var.log_stream_forwarder) > 0 &&
      alltrue([for purpose, entry in var.log_stream_forwarder :
        purpose == "logs" && entry.http_endpoint == null && (
          (entry.destination == "opensearchserverless" && local.selection_functions.logs_aoss &&
          entry.opensearch_serverless != null && entry.splunk == null && var.log_analytics_collection != null) ||
          (entry.destination == "splunk" && local.selection_functions.logs_splunk &&
          entry.splunk != null && entry.opensearch_serverless == null)
        )
      ]), false
    )
    error_message = "Require matching scoped log_stream_forwarder selection and a supported purpose."
  }
  precondition {
    condition     = local.selection_amp == null ? true : try(local.selection_bound && local.selection_functions.metrics_amp, false)
    error_message = "An AMP workspace requires selected Amazon Managed Prometheus."
  }
  precondition {
    condition     = var.log_analytics_collection == null ? true : try(local.selection_bound && local.selection_functions.logs_aoss, false)
    error_message = "The TIMESERIES collection requires Amazon OpenSearch log analytics."
  }
  precondition {
    condition = var.event_integration_adapter == null ? true : try(
      local.selection_bound && length(var.event_integration_adapter) > 0 &&
      length(distinct(local.selection_topics)) == length(local.selection_topics) &&
      alltrue([for purpose, adapter in var.event_integration_adapter :
        (
          (purpose == "pagerduty" && length(adapter.source_topic_arns) > 0 && adapter.destination.delivery_mode == "pagerduty_v2" && local.selection_functions.pagerduty) ||
          (purpose == "helix" && length(adapter.source_topic_arns) == 0 &&
            adapter.helix_route.alarm_arns == tolist([local.signal_observed.composite_alarm.arn]) &&
          adapter.alarm_topic_arn != local.alarm_destination && adapter.destination.delivery_mode == "bmc_helix_v2" && local.selection_functions.bmc_helix)
        )
      ]), false
    )
    error_message = "Require selected vendor purposes, exact v2 modes and disjoint SNS sources. Generic routes lack authorization."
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
    edge                 = "E100"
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
