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

variable "lifecycle_policy" {
  description = "Index lifecycle of the log data streams: rollover at 1 day or 50 GB primary shard (Elastic's recommended shard size bound), warm after 7 days, delete after retention_days."
  type = object({
    rollover_max_age              = optional(string, "1d")
    rollover_max_primary_shard_gb = optional(number, 50)
    warm_after_days               = optional(number, 7)
    retention_days                = optional(number, 30)
  })
  default  = {}
  nullable = false
  validation {
    condition     = var.lifecycle_policy.warm_after_days >= 1 && var.lifecycle_policy.retention_days > var.lifecycle_policy.warm_after_days && var.lifecycle_policy.rollover_max_primary_shard_gb >= 1 && var.lifecycle_policy.rollover_max_primary_shard_gb <= 50
    error_message = "lifecycle_policy needs warm_after_days >= 1, retention_days > warm_after_days and a 1-50 GB shard bound."
  }
}

variable "security_detections" {
  description = "Create Elastic Security detection rules on CloudTrail (siem = elastic_security)."
  type        = bool
  default     = false
  nullable    = false
}
