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

variable "alerting" {
  description = "Alerting profile delays (minutes a problem must stay open before notifying), per Dynatrace severity level."
  type = object({
    availability_delay = optional(number, 0)
    error_delay        = optional(number, 0)
    performance_delay  = optional(number, 10)
    resource_delay     = optional(number, 30)
  })
  default  = {}
  nullable = false
  validation {
    condition     = alltrue([for v in values(var.alerting) : v >= 0 && v <= 10080])
    error_message = "alerting delays must be 0-10080 minutes."
  }
}
