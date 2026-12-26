output "technology_selection_reference" {
  description = "Typed hand-off for consuming roots: interface version, environment and resolved OR / AND / OPTIONAL selections plus a content hash."
  value       = merge(local.selection_document, { sha256 = sha256(jsonencode(local.selection_document)) })

  precondition {
    condition     = local.rules.vault_dynamic_credentials_requires_vault
    error_message = "vault_dynamic_credentials = true requires secrets_management = \"hashicorp_vault\"."
  }
  precondition {
    condition     = local.rules.amp_requires_a_collector
    error_message = "metrics_storage = \"amazon_managed_prometheus\" requires prometheus_collector or opentelemetry_adot for remote_write ingestion."
  }
  precondition {
    condition     = local.rules.self_managed_prometheus_requires_scrape
    error_message = "metrics_storage = \"self_managed_prometheus\" requires prometheus_collector = true."
  }
  precondition {
    condition     = local.rules.appdynamics_requires_otel_collector
    error_message = "apm = \"splunk_appdynamics\" requires opentelemetry_adot = true (the OTLP export collector forwards to the customer-hosted OTIG gateway)."
  }
}

output "modes" {
  description = "Capability to selection mode (OR, AND, OPTIONAL)."
  value       = local.modes
}

output "or_implementation" {
  description = "Resolved OR value per capability with its repository implementation status and source path (null when reference only)."
  value       = local.or_implementation
}

output "reference_only_selections" {
  description = "Selected OR values with no repository implementation. They need an integration contract and evidence before any implementation."
  value       = sort([for capability, item in local.or_implementation : capability if item.status == "reference_only"])
}

output "external_input_required_selections" {
  description = "Selected OR values whose repository side is implemented but needs vendor-supplied inputs (endpoint, account, credentials or a vendor-hosted component) before it can run."
  value       = sort([for capability, item in local.or_implementation : capability if item.status == "preimplementation_external_input"])
}

output "deviations_from_environment_default" {
  description = "OR capabilities whose selection differs from the environment default."
  value       = local.deviations_from_environment_default
}

output "addon_candidates" {
  description = "Kubernetes add-on directories implied by the selection. Candidates only; each keeps its BLOCKED m2a-selection status."
  value       = local.addon_candidates
}

output "activation" {
  description = "Selections never change activation. Existing Closed Draft gates, Owner decisions and m2a-selection statuses stay authoritative."
  value       = { activation_permitted = false, governed_by = "existing gates and Owner decisions" }
}

output "root_bindings" {
  description = "Root inputs and Kubernetes candidate paths that implement each selected capability (pre-implementation; nothing is activated by this output)."
  value       = local.root_bindings
}

output "effective_functions" {
  value = local.effective_functions
}

output "legacy_selection_projection" {
  value = {
    observability_profile           = local.effective_functions.apm_cloudwatch ? "aws_native" : (local.effective_functions.apm_datadog ? "datadog" : null)
    observability_profile_supported = local.effective_functions.apm_cloudwatch || local.effective_functions.apm_datadog
    observability_amp               = local.effective_functions.metrics_amp
    database_engine                 = local.effective_functions.database_rds ? "rds" : "aurora"
  }
}
