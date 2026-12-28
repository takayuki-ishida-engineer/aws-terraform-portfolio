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
  description = "Required environment token (dev, stg, prod)."
  type        = string
  nullable    = false
  validation {
    condition     = contains(["dev", "stg", "prod"], var.environment)
    error_message = "environment must be dev, stg or prod."
  }
}

variable "service" {
  description = "APM application under watch (New Relic appName; the Kubernetes agents operator sets it to the workload name) and its thresholds."
  type = object({
    app_name           = string
    error_pct_warn     = optional(number, 2)
    error_pct_crit     = optional(number, 5)
    p95_latency_warn_s = optional(number, 0.5)
    p95_latency_crit_s = optional(number, 1)
  })
  nullable = false
  validation {
    condition     = can(regex("^[A-Za-z0-9][A-Za-z0-9 ._-]{1,62}$", var.service.app_name)) && var.service.error_pct_warn < var.service.error_pct_crit && var.service.p95_latency_warn_s < var.service.p95_latency_crit_s
    error_message = "service needs an application name and warning thresholds below critical thresholds."
  }
}

variable "runbook_url" {
  description = "Optional runbook URL shown in notifications."
  type        = string
  default     = null
  validation {
    condition     = var.runbook_url == null || can(regex("^https://", var.runbook_url))
    error_message = "runbook_url must be https."
  }
}
