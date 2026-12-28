variable "project" {
  description = "Required project token. Names are <project>-<env>-<type>[-<purpose>]; namespaces are <project>-app and <project>-data."
  type        = string
  nullable    = false
  validation {
    condition     = can(regex("^[a-z][a-z0-9-]{0,14}[a-z0-9]$", var.project))
    error_message = "project must be lowercase letters, digits or hyphens."
  }
}

variable "environment" {
  description = "Required environment token (dev, stg, prod); the deployment.environment APM dimension."
  type        = string
  nullable    = false
  validation {
    condition     = contains(["dev", "stg", "prod"], var.environment)
    error_message = "environment must be dev, stg or prod."
  }
}

variable "service" {
  description = "APM service under watch (service.name of the Splunk OpenTelemetry instrumentation) and thresholds."
  type = object({
    name               = string
    error_pct_warn     = optional(number, 2)
    error_pct_crit     = optional(number, 5)
    p90_latency_warn_s = optional(number, 0.5)
    p90_latency_crit_s = optional(number, 1)
  })
  nullable = false
  validation {
    condition     = can(regex("^[a-z][a-z0-9-]{1,62}$", var.service.name)) && var.service.error_pct_warn < var.service.error_pct_crit && var.service.p90_latency_warn_s < var.service.p90_latency_crit_s
    error_message = "service needs a lowercase name and warning thresholds below critical thresholds."
  }
}

variable "notifications" {
  description = "Detector notification targets in the provider's documented string form (for example \"Email,team@example.com\" or a PagerDuty / Slack integration ID configured in Splunk Observability Cloud)."
  type        = list(string)
  default     = []
  nullable    = false
}
