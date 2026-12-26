# Resource-free production selection. Candidate outputs only.
locals {
  environment = "prod"
}

variable "apm" {
  type    = string
  default = null
}
variable "log_analytics" {
  type    = string
  default = null
}
variable "gitops" {
  type    = string
  default = null
}
variable "artifact_registry" {
  type    = string
  default = null
}
variable "event_streaming" {
  type    = string
  default = null
}
variable "metrics_storage" {
  type    = string
  default = null
}
variable "visualization" {
  type    = string
  default = null
}
variable "secrets_management" {
  type    = string
  default = null
}
variable "relational_database" {
  type    = string
  default = null
}
variable "ai_search" {
  type    = string
  default = null
}
variable "siem" {
  type    = string
  default = null
}
variable "opentelemetry_adot" {
  type     = bool
  nullable = false
}
variable "prometheus_collector" {
  type     = bool
  nullable = false
}
variable "kustomize" {
  type     = bool
  nullable = false
}
variable "sonarqube" {
  type     = bool
  nullable = false
}
variable "trivy" {
  type     = bool
  nullable = false
}
variable "pagerduty" {
  type     = bool
  nullable = false
}
variable "vault_dynamic_credentials" {
  type     = bool
  nullable = false
}
variable "solarwinds_observability" {
  type     = bool
  nullable = false
}
variable "bmc_helix" {
  type     = bool
  nullable = false
}

module "technology_selection" {
  source = "../../../../modules/technology_selection"

  environment               = local.environment
  apm                       = var.apm
  log_analytics             = var.log_analytics
  gitops                    = var.gitops
  artifact_registry         = var.artifact_registry
  event_streaming           = var.event_streaming
  metrics_storage           = var.metrics_storage
  visualization             = var.visualization
  secrets_management        = var.secrets_management
  relational_database       = var.relational_database
  ai_search                 = var.ai_search
  siem                      = var.siem
  opentelemetry_adot        = var.opentelemetry_adot
  prometheus_collector      = var.prometheus_collector
  kustomize                 = var.kustomize
  sonarqube                 = var.sonarqube
  trivy                     = var.trivy
  pagerduty                 = var.pagerduty
  vault_dynamic_credentials = var.vault_dynamic_credentials
  solarwinds_observability  = var.solarwinds_observability
  bmc_helix                 = var.bmc_helix
}

output "technology_selection_reference" {
  value = module.technology_selection.technology_selection_reference
}
output "or_implementation" {
  value = module.technology_selection.or_implementation
}
output "reference_only_selections" {
  value = module.technology_selection.reference_only_selections
}
output "deviations_from_environment_default" {
  value = module.technology_selection.deviations_from_environment_default
}
output "root_bindings" {
  # The shared module also describes a historical DEV-only OTIS route. PROD
  # exports OTIG only, without changing the shared enum or the v1 payload.
  value = {
    for capability, targets in module.technology_selection.root_bindings :
    capability => [
      for target in targets : target
      if target != "kubernetes/gitops/alternatives/apm/appdynamics-otis-export.template.yaml"
    ]
  }
}
output "addon_candidates" {
  value = module.technology_selection.addon_candidates
}
output "activation" {
  value = module.technology_selection.activation
}

variable "selection_scope" {
  type    = object({ project = string, environment = string, partition = string, account_id = string, region = string })
  default = null

  validation {
    condition = var.selection_scope == null ? true : try(
      var.selection_scope.environment == local.environment &&
      var.selection_scope.partition == "aws" && var.selection_scope.region == "ca-central-1" &&
      can(regex("^[a-z]([a-z0-9-]{0,8}[a-z0-9])?$", var.selection_scope.project)) &&
      !can(regex("aws|amazon|cognito", var.selection_scope.project)) &&
      can(regex("^[0-9]{12}$", var.selection_scope.account_id)) &&
      var.selection_scope.account_id != "000000000000", false
    )
    error_message = "Provide the explicit project, AWS account and ca-central-1 scope for this environment."
  }
}

locals {
  selection_functions = module.technology_selection.effective_functions
}

output "selection_reference_candidate" {
  value = var.selection_scope == null ? null : {
    cloud_provider = "aws"
    scope          = var.selection_scope
    selection      = module.technology_selection.technology_selection_reference
  }
}

output "selection_projection_candidate" {
  value = var.selection_scope == null ? null : {
    schema_version       = 1
    status               = "BLOCKED"
    scope                = var.selection_scope
    functions            = local.selection_functions
    legacy               = module.technology_selection.legacy_selection_projection
    activation_permitted = false
    blockers = sort(compact([
      "B10_TRUSTED_SELECTION_PENDING",
      "Q3_ACTIVATION_PENDING",
      local.selection_functions.grafana_managed && local.selection_functions.metrics_prometheus ? "MANAGED_GRAFANA_PRIVATE_PROMETHEUS_ROUTE_UNSUPPORTED" : null,
      local.selection_functions.metrics_amp && !local.selection_functions.prometheus_collector ? "AMP_PROMETHEUS_COLLECTOR_REQUIRED_FOR_CURRENT_BINDING" : null,
      module.technology_selection.legacy_selection_projection.observability_profile_supported ? null : "LEGACY_OBSERVABILITY_PROFILE_UNSUPPORTED",
      local.selection_functions.kustomize ? null : "SAMPLE_APP_KUSTOMIZE_REQUIRED",
      (!local.selection_functions.apm_cloudwatch || local.selection_functions.registry_artifactory_app || local.selection_functions.logs_splunk || local.selection_functions.siem_splunk || local.selection_functions.siem_sumo || local.selection_functions.siem_datadog || local.selection_functions.pagerduty || local.selection_functions.solarwinds || local.selection_functions.bmc_helix) ? "VENDOR_CONTEXT_PENDING" : null
    ]))
  }
}
