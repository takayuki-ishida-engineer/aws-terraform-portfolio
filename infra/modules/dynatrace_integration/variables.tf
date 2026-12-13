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

variable "aws_account_id" {
  description = "Required AWS account ID of this environment."
  type        = string
  nullable    = false
  validation {
    condition     = can(regex("^[0-9]{12}$", var.aws_account_id))
    error_message = "aws_account_id must be 12 digits."
  }
}

variable "dynatrace_principal_arns" {
  description = "Required Dynatrace AWS principal that assumes the monitoring role, as the Dynatrace AWS role-based access documentation gives it for the SaaS deployment (an ActiveGate role ARN when monitoring runs on an environment ActiveGate). Vendor input; never a default."
  type        = set(string)
  nullable    = false
}

variable "tagged_only" {
  description = "Monitor only AWS resources carrying the project tag. true keeps the Dynatrace AWS monitoring (and its AWS API calls) to this portfolio's resources."
  type        = bool
  default     = true
  nullable    = false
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

variable "tags" {
  description = "Additional AWS tags. project, env and managed come from the root provider default_tags."
  type        = map(string)
  default     = {}
}
