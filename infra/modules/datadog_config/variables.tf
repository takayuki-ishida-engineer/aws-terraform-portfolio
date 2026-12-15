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
  description = "Required environment token (dev, stg, prod); used as the Datadog env tag."
  type        = string
  nullable    = false
  validation {
    condition     = contains(["dev", "stg", "prod"], var.environment)
    error_message = "environment must be dev, stg or prod."
  }
}

variable "apm_enabled" {
  description = "Manage the portfolio APM and Kubernetes monitors. Existing default remains true; SIEM-only candidates set false."
  type        = bool
  default     = true
  nullable    = false
}

variable "logs_index_enabled" {
  description = "Manage the existing general-purpose environment logs index. Independent of Cloud SIEM detection and its product-specific security index."
  type        = bool
  default     = true
  nullable    = false
}

variable "logs" {
  description = "Logs index of this environment. Logs arrive through an external ingestion pipeline. retention_days: Standard-tier days (allowed values depend on the Datadog contract); daily_limit bounds ingestion cost."
  type = object({
    retention_days      = optional(number, 15)
    daily_limit         = optional(number, 10000000)
    warning_threshold   = optional(number, 80)
    exclusion_debug_hit = optional(number, 0.9)
  })
  default  = {}
  nullable = false
  validation {
    condition     = var.logs.retention_days >= 3 && var.logs.retention_days <= 90 && var.logs.daily_limit >= 1 && var.logs.warning_threshold >= 50 && var.logs.warning_threshold <= 99 && var.logs.exclusion_debug_hit >= 0 && var.logs.exclusion_debug_hit <= 1
    error_message = "logs needs 3-90 retention days, a positive daily limit, a 50-99 warning threshold and a 0-1 debug sample rate."
  }
}

variable "service" {
  description = "APM service under watch. name is the Kubernetes workload (<project>-sample-api); span is the root span of the Java tracer (servlet.request for servlet / Spring MVC). Thresholds follow the portfolio SLO candidates: error ratio and p95 latency."
  type = object({
    name               = string
    span               = optional(string, "servlet.request")
    error_ratio_warn   = optional(number, 0.02)
    error_ratio_crit   = optional(number, 0.05)
    p95_latency_warn_s = optional(number, 0.5)
    p95_latency_crit_s = optional(number, 1)
  })
  default = null
  validation {
    condition = var.service == null ? !var.apm_enabled : try(
      can(regex("^[a-z][a-z0-9-]{1,62}$", var.service.name)) &&
      var.service.error_ratio_warn < var.service.error_ratio_crit &&
      var.service.p95_latency_warn_s < var.service.p95_latency_crit_s,
      false
    )
    error_message = "APM requires service; when supplied, service needs a lowercase name and warning thresholds below critical thresholds."
  }
}

variable "notify" {
  description = "Notification handles appended to monitor and signal messages (for example @pagerduty-<service> once the PagerDuty integration is set up in Datadog, or @slack-<channel>). Handles are configured in Datadog; no key is passed here."
  type        = list(string)
  default     = []
  nullable    = false
  validation {
    condition     = alltrue([for h in var.notify : can(regex("^@[A-Za-z0-9._@-]{2,120}$", h))])
    error_message = "notify entries must be Datadog @handles."
  }
}

variable "security_rules" {
  description = "Non-secret, normalized Datadog log-detection rule definitions supplied by the cloud-specific caller. Empty creates no rules."
  type = map(object({
    name            = string
    query           = string
    enabled         = optional(bool, true)
    message         = string
    status          = string
    group_by_fields = list(string)
    tags            = list(string)
  }))
  default  = {}
  nullable = false
  validation {
    condition = alltrue([
      for key, rule in var.security_rules : try(
        can(regex("^[a-z][a-z0-9_]{1,62}$", key)) &&
        length(trimspace(rule.name)) > 0 &&
        length(trimspace(rule.query)) > 0 &&
        length(trimspace(rule.message)) > 0 &&
        contains(["high", "critical"], rule.status) &&
        length(rule.group_by_fields) > 0 &&
        alltrue([for f in rule.group_by_fields : length(trimspace(f)) > 0]) &&
        alltrue([for t in rule.tags : length(trimspace(t)) > 0]),
        false
      )
    ])
    error_message = "security_rules needs non-empty rule definitions, high/critical severity and group fields."
  }
}
