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
  description = "Whether the log groups send. False creates the stream without a subscription."
  type        = bool
  default     = false
  nullable    = false
}

variable "log_groups" {
  description = "Log groups by short name. A log group accepts at most two subscription filters, so the reviewed owner of each filter is checked before."
  type        = map(string)
  nullable    = false
  validation {
    condition = length(var.log_groups) >= 1 && length(distinct(values(var.log_groups))) == length(var.log_groups) && alltrue([for name, group in var.log_groups :
      can(regex("^[a-z][a-z0-9-]{1,20}$", name)) && can(regex("^/[A-Za-z0-9_./#-]{1,511}$", group))
    ])
    error_message = "log_groups needs short names and different log group names that begin with a slash."
  }
  validation {
    condition = alltrue([for group in values(var.log_groups) :
      !startswith(group, "/aws/kinesisfirehose/") && !startswith(group, "/aws/lambda/${var.scope.project}-${var.scope.environment}-lambda-log-") && !strcontains(group, "aws-waf-logs-")
    ])
    error_message = "Delivery logs, log functions and the firewall logs with their own archive are refused: they would archive themselves or twice."
  }
}

variable "archive" {
  description = "Bucket data-raw, the prefix of this stream and the data-domain key."
  type        = object({ bucket_name = string, prefix = optional(string, "logs/"), key_arn = string })
  nullable    = false
  validation {
    condition     = var.archive.bucket_name == "${var.scope.project}-${var.scope.environment}-s3-data-raw" && can(regex("^[a-z0-9-]+(/[a-z0-9-]+)*/$", var.archive.prefix)) && can(regex("^arn:aws:kms:${var.scope.region}:${var.scope.account_id}:key/[0-9a-f-]{36}$", var.archive.key_arn))
    error_message = "archive must be the bucket data-raw of the same project and environment, a prefix that ends with a slash and a key of the same account and Region."
  }
}

variable "logs_key_arn" {
  description = "Logs-domain key of the delivery log."
  type        = string
  nullable    = false
  validation {
    condition     = can(regex("^arn:aws:kms:${var.scope.region}:${var.scope.account_id}:key/[0-9a-f-]{36}$", var.logs_key_arn)) && var.logs_key_arn != var.archive.key_arn
    error_message = "logs_key_arn must be another key ARN of the same account and Region."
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

variable "topic_arn" {
  description = "Operations topic."
  type        = string
  nullable    = false
  validation {
    condition     = can(regex("^arn:aws:sns:${var.scope.region}:${var.scope.account_id}:${var.scope.project}-${var.scope.environment}-[a-z0-9-]+$", var.topic_arn))
    error_message = "topic_arn must be a topic of the same project and environment."
  }
}
