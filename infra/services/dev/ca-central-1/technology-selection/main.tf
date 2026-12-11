# Resource-free DEV root. It validates the Technology Selection in
# technology-selection.auto.tfvars and publishes a typed reference that other
# roots may consume later (as network_reference is consumed today).
locals {
  environment = "dev"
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
  value = module.technology_selection.root_bindings
}
output "addon_candidates" {
  value = module.technology_selection.addon_candidates
}
output "activation" {
  value = module.technology_selection.activation
}
