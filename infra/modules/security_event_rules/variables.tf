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
  description = "Whether the rules match. The PROD root passes false until the separate activation step."
  type        = bool
  default     = false
  nullable    = false
}

variable "intake_queue_arn" {
  description = "Queue of the threat response intake. Its policy admits only these rules."
  type        = string
  nullable    = false
  validation {
    condition     = can(regex("^arn:aws:sqs:${var.scope.region}:${var.scope.account_id}:${var.scope.project}-${var.scope.environment}-sqs-[a-z0-9-]+$", var.intake_queue_arn))
    error_message = "intake_queue_arn must be a queue of the project in this account and Region."
  }
}

variable "dead_letter_queue_arn" {
  description = "Queue for events that a target did not accept within one day."
  type        = string
  nullable    = false
  validation {
    condition     = can(regex("^arn:aws:sqs:${var.scope.region}:${var.scope.account_id}:${var.scope.project}-${var.scope.environment}-sqs-[a-z0-9-]+$", var.dead_letter_queue_arn)) && var.dead_letter_queue_arn != var.intake_queue_arn
    error_message = "dead_letter_queue_arn must be another queue of the project in this account and Region."
  }
}

variable "notification_topic_arn" {
  description = "Topic that reaches people directly, independent of the intake."
  type        = string
  nullable    = false
  validation {
    condition     = can(regex("^arn:aws:sns:${var.scope.region}:${var.scope.account_id}:[A-Za-z0-9_-]{1,256}$", var.notification_topic_arn))
    error_message = "notification_topic_arn must be a topic of the same account and Region."
  }
}

variable "secret_reader_role_arns" {
  description = "Roles that read secret values in normal operation. Every other reader becomes a signal."
  type        = set(string)
  nullable    = false
  validation {
    # An event pattern holds at most 2,048 characters.
    condition     = length(var.secret_reader_role_arns) >= 1 && length(join(",", var.secret_reader_role_arns)) <= 1500 && alltrue([for a in var.secret_reader_role_arns : can(regex("^arn:aws:iam::${var.scope.account_id}:role/[A-Za-z0-9+=,.@_/-]+$", a))])
    error_message = "Name exact roles of this account, together at most 1,500 characters."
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
