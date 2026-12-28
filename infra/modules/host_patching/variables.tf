variable "scope" {
  description = "Owning scope from the context module. Not authentication: the root restricts its provider."
  type        = object({ project = string, environment = string, partition = string, account_id = string, region = string })
  nullable    = false
  validation {
    condition     = var.scope.partition == "aws" && contains(["dev", "stg", "prod"], var.scope.environment) && can(regex("^[a-z]([a-z0-9-]{0,8}[a-z0-9])?$", var.scope.project)) && can(regex("^[0-9]{12}$", var.scope.account_id)) && can(regex("^[a-z]{2}(-[a-z]+)+-[0-9]$", var.scope.region))
    error_message = "scope needs partition aws, environment dev, stg or prod, a project token, a 12-digit account ID and a Region name."
  }
}

variable "enabled" {
  description = "Whether the window and the compliance rule work. The PROD root passes false until the separate activation step."
  type        = bool
  default     = false
  nullable    = false
}

variable "hosts" {
  description = "Readback of the hosts that carry the patch group tag: instance ID, tag keys and the owner. The check refuses nodes and group members before any window exists."
  type        = map(object({ instance_id = string, tag_keys = set(string), autoscaling_group = optional(string) }))
  nullable    = false
  validation {
    condition = length(var.hosts) >= 1 && alltrue([for h in values(var.hosts) : (
      can(regex("^i-([0-9a-f]{8}|[0-9a-f]{17})$", h.instance_id)) && contains(h.tag_keys, "PatchGroup") && h.autoscaling_group == null &&
      length([for key in h.tag_keys : key if startswith(key, "eks:") || startswith(key, "karpenter.") || startswith(key, "kubernetes.io/") || startswith(key, "aws:autoscaling:")]) == 0
    )])
    error_message = "Only standalone hosts are patched in place. Nodes of EKS and Karpenter and members of an Auto Scaling group get a new image."
  }
}

variable "approve_after_days" {
  description = "Days between the release of an update and its approval."
  type        = number
  default     = 7
  nullable    = false
  validation {
    condition     = var.approve_after_days >= 1 && var.approve_after_days <= 14 && floor(var.approve_after_days) == var.approve_after_days
    error_message = "approve_after_days must be 1 to 14."
  }
}

variable "rejected_patches" {
  description = "Packages that are never installed. Each entry has its reason in the change that adds it."
  type        = set(string)
  default     = []
  nullable    = false
}

variable "window" {
  description = "Schedule in the format of Systems Manager, IANA time zone and length."
  type        = object({ schedule = string, time_zone = optional(string, "America/Toronto"), hours = optional(number, 3) })
  nullable    = false
  validation {
    condition     = can(regex("^cron[(].+[)]$", var.window.schedule)) && var.window.hours >= 2 && var.window.hours <= 6
    error_message = "window needs a cron schedule and 2 to 6 hours."
  }
}

variable "service_role_arn" {
  description = "Maintenance window role that may send only AWS-RunPatchBaseline to hosts of the patch group."
  type        = string
  nullable    = false
  validation {
    condition     = can(regex("^arn:aws:iam::${var.scope.account_id}:role/${var.scope.project}-${var.scope.environment}-role-[a-z0-9-]+$", var.service_role_arn))
    error_message = "service_role_arn must be a role of the same project and environment."
  }
}

variable "log_group_name" {
  description = "Encrypted log group for the output of the command."
  type        = string
  nullable    = false
  validation {
    condition     = startswith(var.log_group_name, "/${var.scope.project}/${var.scope.environment}/")
    error_message = "log_group_name must be a group of the same project and environment."
  }
}

variable "event_bus" {
  description = "Operations bus and the role that EventBridge uses to send to it."
  type        = object({ name = string, role_arn = string })
  nullable    = false
  validation {
    condition     = startswith(var.event_bus.name, "${var.scope.project}-${var.scope.environment}-") && can(regex("^arn:aws:iam::${var.scope.account_id}:role/", var.event_bus.role_arn))
    error_message = "event_bus must be the operations bus of the same project and environment."
  }
}
