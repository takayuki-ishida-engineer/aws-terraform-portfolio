# Terraform object conversion may discard fields and coerce values. B10 must
# authenticate lineage and validate raw JSON independently of this v1 checksum.
variable "expected_scope" {
  type     = object({ project = string, environment = string, partition = string, account_id = string, region = string })
  nullable = false
}

variable "selection_reference" {
  type = object({
    cloud_provider = string
    scope          = object({ project = string, environment = string, partition = string, account_id = string, region = string })
    selection      = object({ interface_version = number, environment = string, or = map(string), and = map(bool), optional = map(bool), sha256 = string })
  })
  default = null

  validation {
    condition = var.selection_reference == null ? true : try(
      var.selection_reference.cloud_provider == "aws" &&
      var.selection_reference.scope == var.expected_scope &&
      contains(["dev", "stg", "prod"], var.expected_scope.environment) &&
      var.expected_scope.partition == "aws" && var.expected_scope.region == "ca-central-1" &&
      can(regex("^[a-z]([a-z0-9-]{0,8}[a-z0-9])?$", var.expected_scope.project)) &&
      !can(regex("aws|amazon|cognito", var.expected_scope.project)) &&
      can(regex("^[0-9]{12}$", var.expected_scope.account_id)) &&
      var.selection_reference.selection.interface_version == 1 &&
      var.selection_reference.selection.environment == var.expected_scope.environment &&
      toset(keys(var.selection_reference.selection.or)) == toset(["apm", "log_analytics", "gitops", "artifact_registry", "event_streaming", "metrics_storage", "visualization", "secrets_management", "relational_database", "ai_search", "siem"]) &&
      alltrue([for v in values(var.selection_reference.selection.or) : trimspace(v) != ""]) &&
      toset(keys(var.selection_reference.selection.and)) == toset(["opentelemetry_adot", "prometheus_collector", "kustomize", "sonarqube", "trivy", "pagerduty"]) &&
      alltrue([for v in values(var.selection_reference.selection.and) : v != null]) &&
      toset(keys(var.selection_reference.selection.optional)) == toset(["vault_dynamic_credentials", "solarwinds_observability", "bmc_helix"]) &&
      alltrue([for v in values(var.selection_reference.selection.optional) : v != null]) &&
      can(regex("^[a-f0-9]{64}$", var.selection_reference.selection.sha256)) &&
      var.selection_reference.selection.sha256 == sha256(jsonencode({
        interface_version = var.selection_reference.selection.interface_version
        environment       = var.selection_reference.selection.environment
        or                = var.selection_reference.selection.or
        and               = var.selection_reference.selection.and
        optional          = var.selection_reference.selection.optional
      })), false
    )
    error_message = "Require a complete resolved v1 selection for this exact AWS scope with matching Terraform checksum."
  }
}

module "resolved" {
  source   = "../technology_selection"
  for_each = var.selection_reference == null ? {} : { candidate = var.selection_reference.selection }

  environment               = var.expected_scope.environment
  apm                       = each.value.or["apm"]
  log_analytics             = each.value.or["log_analytics"]
  gitops                    = each.value.or["gitops"]
  artifact_registry         = each.value.or["artifact_registry"]
  event_streaming           = each.value.or["event_streaming"]
  metrics_storage           = each.value.or["metrics_storage"]
  visualization             = each.value.or["visualization"]
  secrets_management        = each.value.or["secrets_management"]
  relational_database       = each.value.or["relational_database"]
  ai_search                 = each.value.or["ai_search"]
  siem                      = each.value.or["siem"]
  opentelemetry_adot        = each.value.and["opentelemetry_adot"]
  prometheus_collector      = each.value.and["prometheus_collector"]
  kustomize                 = each.value.and["kustomize"]
  sonarqube                 = each.value.and["sonarqube"]
  trivy                     = each.value.and["trivy"]
  pagerduty                 = each.value.and["pagerduty"]
  vault_dynamic_credentials = each.value.optional["vault_dynamic_credentials"]
  solarwinds_observability  = each.value.optional["solarwinds_observability"]
  bmc_helix                 = each.value.optional["bmc_helix"]
}

locals {
  selection_matches = var.selection_reference == null ? true : jsonencode(module.resolved["candidate"].technology_selection_reference) == jsonencode(var.selection_reference.selection)
}

output "reference" {
  value = var.selection_reference
  precondition {
    condition     = local.selection_matches
    error_message = "The producer must reproduce every supplied v1 field and satisfy its cross-capability rules."
  }
}

output "functions" {
  value = var.selection_reference == null ? tomap({}) : module.resolved["candidate"].effective_functions
  precondition {
    condition     = local.selection_matches
    error_message = "The producer must reproduce every supplied v1 field and satisfy its cross-capability rules."
  }
}

output "legacy" {
  value = var.selection_reference == null ? null : module.resolved["candidate"].legacy_selection_projection
  precondition {
    condition     = local.selection_matches
    error_message = "The producer must reproduce every supplied v1 field and satisfy its cross-capability rules."
  }
}

output "activation_permitted" {
  value = false
}
