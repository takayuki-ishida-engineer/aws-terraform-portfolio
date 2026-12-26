variable "scope" {
  description = "Owning scope from the context module. Not authentication: the root restricts its provider."
  type        = object({ project = string, environment = string, partition = string, account_id = string, region = string })
  nullable    = false
  validation {
    condition     = var.scope.partition == "aws" && contains(["dev", "stg", "prod"], var.scope.environment) && can(regex("^[a-z]([a-z0-9-]{0,8}[a-z0-9])?$", var.scope.project)) && can(regex("^[0-9]{12}$", var.scope.account_id)) && can(regex("^[a-z]{2}(-[a-z]+)+-[0-9]$", var.scope.region))
    error_message = "scope needs partition aws, environment dev, stg or prod, a project token, a 12-digit account ID and a Region name."
  }
}

variable "purpose" {
  description = "Domain of the messages, part of the topic and schedule names."
  type        = string
  nullable    = false
  validation {
    condition     = can(regex("^[a-z][a-z0-9]{1,15}$", var.purpose)) && !contains(["security", "operations", "response"], var.purpose)
    error_message = "purpose needs 2 to 16 lowercase letters or digits and is none of the operations topics."
  }
}

variable "enabled" {
  description = "Whether schedules run and alarms notify. The PROD root passes false until the separate activation step."
  type        = bool
  default     = false
  nullable    = false
}

variable "operations_key_arn" {
  description = "Operations-domain key of queues and topic."
  type        = string
  nullable    = false
  validation {
    condition     = can(regex("^arn:aws:kms:${var.scope.region}:${var.scope.account_id}:key/[0-9a-f-]{36}$", var.operations_key_arn))
    error_message = "operations_key_arn must be a key ARN of the same account and Region."
  }
}

variable "publisher_role_arns" {
  description = "Roles that may publish. Reading a queue is granted in the role of its consumer."
  type        = set(string)
  nullable    = false
  validation {
    condition     = length(var.publisher_role_arns) >= 1 && alltrue([for a in var.publisher_role_arns : can(regex("^arn:aws:iam::${var.scope.account_id}:role/[A-Za-z0-9+=,.@_/-]+$", a))])
    error_message = "Name at least one role of this account."
  }
}

variable "queues" {
  description = "Queue per consumer. visibility_seconds is six times the longest processing time. filter is a JSON filter policy of the topic; null receives only schedules and direct messages."
  type = map(object({
    visibility_seconds     = number
    retention_seconds      = optional(number, 345600)
    tries                  = optional(number, 5)
    oldest_message_seconds = optional(number, 900)
    filter                 = optional(string)
  }))
  nullable = false
  validation {
    condition = length(var.queues) >= 1 && alltrue([for name, q in var.queues : (
      can(regex("^[a-z][a-z0-9-]{1,30}$", name)) && !endswith(name, "-dlq") && q.visibility_seconds >= 30 && q.visibility_seconds <= 43200 &&
      q.retention_seconds >= 3600 && q.retention_seconds <= 1209600 && q.tries >= 2 && q.tries <= 20 && q.oldest_message_seconds >= 60 && (q.filter == null || can(jsondecode(q.filter)))
    )])
    error_message = "queues are outside the documented limits."
  }
}

variable "schedules" {
  description = "Jobs by name: expression, time zone and the queue that receives the job message."
  type        = map(object({ expression = string, timezone = optional(string, "UTC"), queue = string }))
  default     = {}
  nullable    = false
  validation {
    condition     = alltrue([for name, s in var.schedules : can(regex("^[a-z][a-z0-9-]{1,20}$", name)) && can(regex("^(cron|rate)[(].+[)]$", s.expression)) && contains(keys(var.queues), s.queue)])
    error_message = "schedules need a short name, a cron or rate expression and a queue of this module."
  }
}

variable "permissions_boundary_arn" {
  description = "Service boundary of the permissions_boundaries module."
  type        = string
  nullable    = false
  validation {
    condition     = can(regex("^arn:aws:iam::${var.scope.account_id}:policy/[A-Za-z0-9+=,.@_/-]+$", var.permissions_boundary_arn))
    error_message = "permissions_boundary_arn must be a policy of this account."
  }
}

variable "alarm_topic_arn" {
  description = "Operations topic. Null leaves the alarms to the operations intake."
  type        = string
  default     = null
}
