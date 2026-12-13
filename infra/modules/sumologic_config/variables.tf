variable "project" {
  description = "Required project token. Names are <project>-<env>-<type>[-<purpose>]."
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

variable "retention_days" {
  description = "Partition retention for this environment's security data. 365 days covers a yearly audit look-back; only effective on accounts with variable retention (Sumo Logic partition documentation)."
  type        = number
  default     = 365
  nullable    = false
  validation {
    condition     = var.retention_days >= 1 && var.retention_days <= 5000
    error_message = "retention_days must be 1-5000."
  }
}

variable "notify_emails" {
  description = "Email recipients of the security monitors (PagerDuty and other webhook connections hold keys and are configured in Sumo Logic)."
  type        = list(string)
  default     = []
  nullable    = false
  validation {
    condition     = alltrue([for e in var.notify_emails : can(regex("^[^@\\s]+@[^@\\s]+\\.[a-z]{2,}$", e))])
    error_message = "notify_emails must be email addresses."
  }
}

variable "security_category" {
  type     = string
  nullable = false
  validation {
    condition = (
      can(regex("^[a-z][a-z0-9-]*/(dev|stg|prod)/[a-z0-9][a-z0-9/_-]*$", var.security_category)) &&
      startswith(var.security_category, "${var.project}/${var.environment}/")
    )
    error_message = "Use a dedicated security category under the project and environment."
  }
}

variable "log_monitors" {
  type     = map(object({ name = string, query = string }))
  nullable = false
  validation {
    condition = alltrue([
      for key, monitor in var.log_monitors : try(
        can(regex("^[a-z0-9_]+$", key)) &&
        trimspace(monitor.name) != "" &&
        startswith(monitor.query, "_sourceCategory=${var.security_category} | ") &&
        !can(regex("[\r\n]", monitor.query)),
        false
      )
    ])
    error_message = "Supply named single-line monitor queries beginning with the exact security category filter."
  }
}

variable "cse_match_rules" {
  type = map(object({
    name                   = string
    expression             = string
    name_expression        = string
    description_expression = string
    summary_expression     = optional(string)
    entity_selectors       = list(object({ entity_type = string, expression = string }))
    severity               = number
    tags                   = optional(list(string), [])
    suppression_window_ms  = optional(number, 3600000)
  }))
  default  = {}
  nullable = false
  validation {
    condition = try(
      length(distinct([for r in values(var.cse_match_rules) : trimspace(r.name)])) == length(var.cse_match_rules) &&
      alltrue([
        for key, r in var.cse_match_rules : (
          can(regex("^[a-z][a-z0-9_]*$", key)) &&
          trimspace(r.name) != "" && trimspace(r.expression) != "" &&
          trimspace(r.name_expression) != "" && trimspace(r.description_expression) != "" &&
          (r.summary_expression == null ? true : trimspace(r.summary_expression) != "") &&
          length(r.entity_selectors) > 0 &&
          alltrue([for e in r.entity_selectors : trimspace(e.entity_type) != "" && trimspace(e.expression) != ""]) &&
          r.severity == floor(r.severity) && r.severity >= 1 && r.severity <= 10 &&
          r.suppression_window_ms == floor(r.suppression_window_ms) &&
          r.suppression_window_ms > 0 && r.suppression_window_ms < 604800000 &&
          alltrue([for tag in r.tags : trimspace(tag) != ""])
        )
      ]), false
    )
    error_message = "Provide unique named CSE rules with valid keys, expressions, selectors, tags, integer severity 1-10 and a positive integer window below seven days."
  }
}
