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

variable "retention_days" {
  description = "Index retention (frozenTimePeriodInSecs) per data class: logs 90 days (incident look-back and cost), security 365 days (yearly audit look-back)."
  type = object({
    logs     = optional(number, 90)
    security = optional(number, 365)
  })
  default  = {}
  nullable = false
  validation {
    condition     = var.retention_days.logs >= 1 && var.retention_days.security >= var.retention_days.logs && var.retention_days.security <= 3650
    error_message = "retention_days needs logs >= 1 and logs <= security <= 3650."
  }
}

variable "max_index_size_mb" {
  description = "Upper bound of each index (maxTotalDataSizeMB). Oldest data freezes first when reached, a storage cost guard. 500000 MB is the Splunk default."
  type        = number
  default     = 500000
  nullable    = false
}

variable "security_detections" {
  description = "Create the CloudTrail saved-search alerts for a separately reviewed raw route. Enterprise Security correlation searches are content of the ES app and stay outside this module."
  type        = bool
  default     = false
  nullable    = false
  validation {
    condition     = !var.security_detections || var.security_index_enabled
    error_message = "Raw searches require the security index."
  }
}

variable "alert_emails" {
  description = "Recipients of the saved-search alerts. Webhook and PagerDuty actions carry keys and are configured in Splunk."
  type        = list(string)
  default     = []
  nullable    = false
  validation {
    condition     = alltrue([for e in var.alert_emails : can(regex("^[^@\\s]+@[^@\\s]+\\.[a-z]{2,}$", e))])
    error_message = "alert_emails must be email addresses."
  }
}

variable "logs_enabled" {
  type     = bool
  nullable = false
  default  = true
  validation {
    condition     = var.logs_enabled || var.security_index_enabled
    error_message = "Select at least one Splunk index."
  }
}

variable "security_index_enabled" {
  type     = bool
  nullable = false
  default  = true
}
