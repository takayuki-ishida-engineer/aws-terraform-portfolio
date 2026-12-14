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
  expected_scope      = { project = var.project, environment = local.environment, partition = "aws", account_id = var.aws_account_id, region = local.region }
  selection_reference = var.technology_selection_reference
}

locals {
  selection_functions = module.selection_binding.functions
  selection_bound     = var.technology_selection_reference != null
  selection_v1        = try(module.selection_binding.reference.selection, null)
}

variable "datadog_support_logs_context" {
  type = object({
    scope = object({project=string,environment=string,partition=string,account_id=string,region=string})
    source_group_names = set(string)
    reviewed_route_sha256 = string
  })
  default = null
  validation {
    condition = var.datadog_support_logs_context == null ? true : try(
      local.selection_bound && local.selection_functions.apm_datadog &&
      var.datadog_support_logs_context.scope == { project = var.project, environment = local.environment, partition = "aws", account_id = var.aws_account_id, region = local.region } &&
      length(var.datadog_support_logs_context.source_group_names) >= 1 &&
      length(var.datadog_support_logs_context.source_group_names) <= 50 &&
      alltrue([for name in var.datadog_support_logs_context.source_group_names : can(regex("^[A-Za-z0-9_./#-]{1,512}$", name))]) &&
      can(regex("^[0-9a-f]{64}$", var.datadog_support_logs_context.reviewed_route_sha256)), false
    )
    error_message = "Support logs need scoped Datadog APM, literal source groups and offline route metadata."
  }
}

locals {
  vendor_status = local.selection_bound ? tomap({
      datadog = !(local.selection_functions.apm_datadog || local.selection_functions.siem_datadog) ? "NOT_SELECTED" : (var.datadog == null ? "INPUT_REQUIRED" : "BOUND_OFFLINE")
      newrelic = !(local.selection_functions.apm_newrelic) ? "NOT_SELECTED" : (var.newrelic == null ? "INPUT_REQUIRED" : "BOUND_OFFLINE")
      splunk_observability = !(local.selection_functions.apm_splunk_observability) ? "NOT_SELECTED" : (var.splunk_observability == null ? "INPUT_REQUIRED" : "BOUND_OFFLINE")
      dynatrace = !(local.selection_functions.apm_dynatrace) ? "NOT_SELECTED" : (var.dynatrace == null ? "INPUT_REQUIRED" : "BOUND_OFFLINE")
      sumologic = !(local.selection_functions.siem_sumo) ? "NOT_SELECTED" : (var.sumologic == null ? "INPUT_REQUIRED" : (true) ? "BLOCKED_CONTEXT" : "BOUND_OFFLINE")
      splunk_platform = !(local.selection_functions.logs_splunk || local.selection_functions.siem_splunk) ? "NOT_SELECTED" : (var.splunk_platform == null ? "INPUT_REQUIRED" : (local.selection_functions.siem_splunk) ? "BLOCKED_CONTEXT" : "BOUND_OFFLINE")
      elastic = !(local.selection_functions.logs_elastic || local.selection_functions.siem_elastic || local.selection_functions.ai_elastic) ? "NOT_SELECTED" : (var.elastic == null ? "INPUT_REQUIRED" : "BOUND_OFFLINE")
      pagerduty = !(local.selection_functions.pagerduty) ? "NOT_SELECTED" : (var.pagerduty == null ? "INPUT_REQUIRED" : "BOUND_OFFLINE")
      grafana = !(local.selection_functions.grafana_self_managed || local.selection_functions.grafana_managed) ? "NOT_SELECTED" : (var.grafana == null ? "INPUT_REQUIRED" : ((local.selection_functions.grafana_managed && local.selection_functions.metrics_prometheus) || (local.selection_functions.metrics_amp && !local.selection_functions.prometheus_collector)) ? "BLOCKED_CONTEXT" : "BOUND_OFFLINE")
      solarwinds = !(local.selection_functions.solarwinds) ? "NOT_SELECTED" : (var.solarwinds == null ? "INPUT_REQUIRED" : (true) ? "BLOCKED_CONTEXT" : "BOUND_OFFLINE")
  }) : tomap({ for name in ["datadog","newrelic","splunk_observability","dynatrace","sumologic","splunk_platform","elastic","pagerduty","grafana","solarwinds"] : name => "SELECTION_REQUIRED" })
}

output "effective_selection_candidate" {
  value = {
    schema_version       = 1
    status               = "BLOCKED"
    activation_permitted = false
    reference            = module.selection_binding.reference
    functions            = local.selection_functions
    input_status         = local.vendor_status
    blockers = !local.selection_bound ? ["SELECTION_REQUIRED","B10_TRUSTED_SELECTION_PENDING","Q3_ACTIVATION_PENDING"] : sort(compact([
      "B10_TRUSTED_SELECTION_PENDING",
      "Q3_ACTIVATION_PENDING",
      local.selection_functions.grafana_managed && local.selection_functions.metrics_prometheus ? "MANAGED_GRAFANA_PRIVATE_PROMETHEUS_ROUTE_UNSUPPORTED" : null,
      local.selection_functions.metrics_amp && !local.selection_functions.prometheus_collector ? "AMP_PROMETHEUS_COLLECTOR_REQUIRED_FOR_CURRENT_BINDING" : null,
      (!local.selection_functions.apm_cloudwatch || local.selection_functions.logs_splunk || local.selection_functions.siem_splunk || local.selection_functions.siem_sumo || local.selection_functions.siem_datadog || local.selection_functions.pagerduty || local.selection_functions.solarwinds || local.selection_functions.bmc_helix) ? "O23_FIREWALL_READBACK_PENDING" : null,
      local.selection_functions.solarwinds ? "HYBRID_SCOPE_EVIDENCE_PENDING" : null,
      local.selection_functions.siem_splunk ? "SPLUNK_ES_NATIVE_CONTENT_PENDING" : null,
      local.selection_functions.logs_splunk || local.selection_functions.siem_splunk ? "SPLUNK_HEC_INDEX_BINDING_PENDING" : null,
      local.selection_functions.siem_sumo ? "SUMO_CSE_MAPPING_PENDING" : null,
      local.selection_functions.siem_sumo ? "SUMO_COMPLEMENTARY_SOURCE_DISJOINT_EVIDENCE_PENDING" : null,
      local.selection_functions.siem_elastic || local.selection_functions.siem_datadog || local.selection_functions.siem_sumo || local.selection_functions.siem_splunk ? "NATIVE_SIEM_ROUTE_PENDING" : null,
      var.datadog_support_logs_context != null ? "LOG_ROUTE_RECEIPT_PENDING" : null,
      local.selection_functions.pagerduty ? "EVENT_ROUTE_OWNERSHIP_PENDING" : null,
      "PROVIDER_AUTHENTICATION_UNVERIFIED"
    ]))
  }
  precondition {
    condition = var.datadog_support_logs_context == null ? true : try(local.selection_bound && local.selection_functions.apm_datadog, false)
    error_message = "Datadog support logs require selected Datadog APM."
  }
  precondition {
    condition = var.datadog == null ? true : try(
      local.selection_bound && (local.selection_functions.apm_datadog || local.selection_functions.siem_datadog) &&
      !var.datadog.cspm &&
      var.datadog.apm_enabled == local.selection_functions.apm_datadog &&
      var.datadog.cloud_siem == local.selection_functions.siem_datadog &&
      (var.datadog.security_lake != null) == local.selection_functions.siem_datadog &&
      var.datadog.logs_index_enabled == (local.selection_functions.apm_datadog && var.datadog_support_logs_context != null), false
    )
    error_message = "Require a matching scoped selection and consistent datadog settings."
  }
  precondition {
    condition = var.newrelic == null ? true : try(
      local.selection_bound && (local.selection_functions.apm_newrelic), false
    )
    error_message = "Require a matching scoped selection and consistent newrelic settings."
  }
  precondition {
    condition = var.splunk_observability == null ? true : try(
      local.selection_bound && (local.selection_functions.apm_splunk_observability), false
    )
    error_message = "Require a matching scoped selection and consistent splunk_observability settings."
  }
  precondition {
    condition = var.dynatrace == null ? true : try(
      local.selection_bound && (local.selection_functions.apm_dynatrace), false
    )
    error_message = "Require a matching scoped selection and consistent dynatrace settings."
  }
  precondition {
    condition = var.sumologic == null ? true : try(
      local.selection_bound && (local.selection_functions.siem_sumo) &&
      can(regex("^[A-Fa-f0-9]{6,32}$", var.sumologic.account_id)) &&
      var.sumologic.cloudtrail == null && length(var.sumologic.principal_arns) == 0, false
    )
    error_message = "Require selected native Sumo and no polling principals. SUMO_COMPLEMENTARY_SOURCE_DISJOINT_EVIDENCE_PENDING."
  }
  precondition {
    condition = var.splunk_platform == null ? true : try(
      local.selection_bound && (local.selection_functions.logs_splunk || local.selection_functions.siem_splunk) &&
      var.splunk_platform.logs_enabled == local.selection_functions.logs_splunk &&
      var.splunk_platform.security_index_enabled == local.selection_functions.siem_splunk &&
      !var.splunk_platform.security_detections, false
    )
    error_message = "Require a matching scoped selection and consistent splunk_platform settings."
  }
  precondition {
    condition = var.elastic == null ? true : try(
      local.selection_bound && (local.selection_functions.logs_elastic || local.selection_functions.siem_elastic || local.selection_functions.ai_elastic) &&
      var.elastic.logs_enabled == local.selection_functions.logs_elastic &&
      var.elastic.security_detections == local.selection_functions.siem_elastic &&
      (var.elastic.security_lake != null) == local.selection_functions.siem_elastic &&
      (var.elastic.ai_search != null) == local.selection_functions.ai_elastic &&
      (local.selection_functions.logs_elastic || (length(var.elastic.external_log_data_stream_names) == 0 && length(var.elastic.ilm_attachment_template_names) == 0)), false
    )
    error_message = "Require a matching scoped selection and consistent elastic settings."
  }
  precondition {
    condition = var.pagerduty == null ? true : try(
      local.selection_bound && (local.selection_functions.pagerduty), false
    )
    error_message = "Require a matching scoped selection and consistent pagerduty settings."
  }
  precondition {
    condition = var.grafana == null ? true : try(
      local.selection_bound && (local.selection_functions.grafana_self_managed || local.selection_functions.grafana_managed) &&
      jsonencode(var.grafana.selection_reference) == jsonencode(local.selection_v1) &&
      !(local.selection_functions.grafana_managed && local.selection_functions.metrics_prometheus) &&
      (!local.selection_functions.metrics_amp || local.selection_functions.prometheus_collector), false
    )
    error_message = "Require a matching scoped selection and consistent grafana settings."
  }
  precondition {
    condition = var.solarwinds == null ? true : try(
      local.selection_bound && (local.selection_functions.solarwinds), false
    )
    error_message = "Require a matching scoped selection and consistent solarwinds settings."
  }
}
