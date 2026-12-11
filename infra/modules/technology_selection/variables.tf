# =============================================================================
# Technology Selection inputs (Architecture Option C, Technology Selection Matrix)
#
# Modes
#   OR       : one primary implementation per capability. Type string, closed
#              value list, validated. null means "use the environment default".
#   AND      : independent component enabled in addition to others. Type bool.
#   OPTIONAL : extension adopted only when its stated condition exists. Type bool.
#   CONTEXT  : design context, not a selector (Cosign / Checkov, GitHub Actions
#              OIDC / private CodeBuild). Intentionally no variable.
#
# A selection is design intent only. It never creates, enables or activates a
# resource and never changes an existing Closed Draft or activation gate.
# =============================================================================

variable "environment" {
  description = "Environment whose defaults apply to null OR selections."
  type        = string
  nullable    = false
  validation {
    condition     = contains(["dev", "stg", "prod"], var.environment)
    error_message = "environment must be dev, stg or prod."
  }
}

# ----------------------------------------------------------------------------- OR

variable "apm" {
  description = "Cloud & AI Observability: primary APM backend (OR). null = environment default."
  type        = string
  default     = null
  validation {
    condition     = var.apm == null || contains(["cloudwatch_application_signals", "datadog", "dynatrace", "new_relic", "splunk_observability_cloud", "splunk_appdynamics"], var.apm)
    error_message = "apm must be null or one of: cloudwatch_application_signals, datadog, dynatrace, new_relic, splunk_observability_cloud, splunk_appdynamics."
  }
}

variable "log_analytics" {
  description = "Log analytics backend (OR). CloudWatch Logs stays retained regardless. null = environment default."
  type        = string
  default     = null
  validation {
    condition     = var.log_analytics == null || contains(["unselected", "amazon_opensearch", "elastic_stack", "splunk"], var.log_analytics)
    error_message = "log_analytics must be null or one of: unselected, amazon_opensearch, elastic_stack, splunk."
  }
}

variable "gitops" {
  description = "GitOps reconciler (OR). Exactly one reconciler owns a workload; no dual ownership. null = environment default."
  type        = string
  default     = null
  validation {
    condition     = var.gitops == null || contains(["eks_argocd_capability", "flux_cd"], var.gitops)
    error_message = "gitops must be null or one of: eks_argocd_capability, flux_cd."
  }
}

variable "artifact_registry" {
  description = "Application container image registry (OR). ECR stays for locked platform images. null = environment default."
  type        = string
  default     = null
  validation {
    condition     = var.artifact_registry == null || contains(["amazon_ecr", "jfrog_artifactory"], var.artifact_registry)
    error_message = "artifact_registry must be null or one of: amazon_ecr, jfrog_artifactory."
  }
}

variable "event_streaming" {
  description = "Kafka-compatible event streaming (OR), used only when the streaming capability is in scope. null = environment default."
  type        = string
  default     = null
  validation {
    condition     = var.event_streaming == null || contains(["amazon_msk", "self_managed_kafka"], var.event_streaming)
    error_message = "event_streaming must be null or one of: amazon_msk, self_managed_kafka."
  }
}

variable "metrics_storage" {
  description = "Primary Prometheus metrics backend (OR). null = environment default."
  type        = string
  default     = null
  validation {
    condition     = var.metrics_storage == null || contains(["amazon_managed_prometheus", "self_managed_prometheus"], var.metrics_storage)
    error_message = "metrics_storage must be null or one of: amazon_managed_prometheus, self_managed_prometheus."
  }
}

variable "visualization" {
  description = "Primary metrics dashboard (OR). null = environment default."
  type        = string
  default     = null
  validation {
    condition     = var.visualization == null || contains(["self_managed_grafana", "amazon_managed_grafana"], var.visualization)
    error_message = "visualization must be null or one of: self_managed_grafana, amazon_managed_grafana."
  }
}

variable "secrets_management" {
  description = "Application secret backend (OR). AWS service dependencies keep Secrets Manager. null = environment default."
  type        = string
  default     = null
  validation {
    condition     = var.secrets_management == null || contains(["aws_secrets_manager", "hashicorp_vault"], var.secrets_management)
    error_message = "secrets_management must be null or one of: aws_secrets_manager, hashicorp_vault."
  }
}

variable "relational_database" {
  description = "Relational database engine (OR). null = environment default (DEV RDS, STG/PROD Aurora)."
  type        = string
  default     = null
  validation {
    condition     = var.relational_database == null || contains(["rds_postgresql", "aurora_postgresql"], var.relational_database)
    error_message = "relational_database must be null or one of: rds_postgresql, aurora_postgresql."
  }
}

variable "ai_search" {
  description = "AI Search & Data Platform: vector / hybrid search for RAG only (OR). Separate from A4 data search and log analytics. null = environment default."
  type        = string
  default     = null
  validation {
    condition     = var.ai_search == null || contains(["unselected", "amazon_opensearch_service", "elasticsearch"], var.ai_search)
    error_message = "ai_search must be null or one of: unselected, amazon_opensearch_service, elasticsearch."
  }
}

variable "siem" {
  description = "AI-powered Security & SIEM (OR). Complements, never replaces, AWS security services. null = environment default."
  type        = string
  default     = null
  validation {
    condition     = var.siem == null || contains(["unselected", "splunk_enterprise_security", "elastic_security", "sumo_logic_cloud_siem", "datadog_cloud_siem"], var.siem)
    error_message = "siem must be null or one of: unselected, splunk_enterprise_security, elastic_security, sumo_logic_cloud_siem, datadog_cloud_siem."
  }
}

# ---------------------------------------------------------------------------- AND

variable "opentelemetry_adot" {
  description = "AND: OpenTelemetry / ADOT collector (telemetry collection and export)."
  type        = bool
  default     = true
  nullable    = false
}

variable "prometheus_collector" {
  description = "AND: Prometheus collector (scrape; remote_write when AMP is the backend)."
  type        = bool
  default     = true
  nullable    = false
}

variable "kustomize" {
  description = "AND: Kustomize overlays for GitOps rendering."
  type        = bool
  default     = false
  nullable    = false
}

variable "sonarqube" {
  description = "AND: SonarQube static analysis / quality gate in CI (not hosted in EKS by assumption)."
  type        = bool
  default     = false
  nullable    = false
}

variable "trivy" {
  description = "AND: Trivy image / manifest scanning in CI (existing S8 design; activation stays blocked)."
  type        = bool
  default     = true
  nullable    = false
}

variable "pagerduty" {
  description = "AND: PagerDuty incident escalation from Alertmanager."
  type        = bool
  default     = false
  nullable    = false
}

# ----------------------------------------------------------------------- OPTIONAL

variable "vault_dynamic_credentials" {
  description = "OPTIONAL: Vault dynamic credentials and lease lifecycle. Requires secrets_management = hashicorp_vault."
  type        = bool
  default     = false
  nullable    = false
}

variable "solarwinds_observability" {
  description = "OPTIONAL: SolarWinds hybrid infrastructure / network monitoring. Only when hybrid, network or data-center scope exists."
  type        = bool
  default     = false
  nullable    = false
}

variable "bmc_helix" {
  description = "OPTIONAL: BMC Helix enterprise AIOps / ITSM / CMDB integration. Only when enterprise service management requirements exist."
  type        = bool
  default     = false
  nullable    = false
}
