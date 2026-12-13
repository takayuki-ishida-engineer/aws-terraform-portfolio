variable "project" {
  description = "Required project token."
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

variable "escalation" {
  description = "Required escalation targets: existing PagerDuty schedule IDs (on-call rotations) or user IDs, in escalation order, and the minutes before each level escalates. Team and people records are organization data, so they are inputs."
  type = list(object({
    delay_minutes = number
    targets = list(object({
      type = string
      id   = string
    }))
  }))
  nullable = false
  validation {
    condition     = length(var.escalation) >= 1 && alltrue([for r in var.escalation : r.delay_minutes >= 5 && length(r.targets) >= 1 && alltrue([for t in r.targets : contains(["schedule_reference", "user_reference"], t.type) && can(regex("^P[A-Z0-9]{6}$", t.id))])])
    error_message = "escalation needs at least one rule of >= 5 minutes with schedule_reference or user_reference targets (PagerDuty IDs)."
  }
}

variable "team_id" {
  description = "Optional existing PagerDuty team ID owning the escalation policy."
  type        = string
  default     = null
  validation {
    condition     = var.team_id == null || can(regex("^P[A-Z0-9]{6}$", var.team_id))
    error_message = "team_id must be a PagerDuty ID."
  }
}

variable "urgency" {
  description = "Incident urgency: high pages and escalates (PROD), low notifies without escalating (DEV/STG)."
  type        = string
  default     = "high"
  nullable    = false
  validation {
    condition     = contains(["high", "low"], var.urgency)
    error_message = "urgency must be high or low."
  }
}
