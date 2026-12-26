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
  description = "Whether the groups notify and the log anomaly detectors learn. The PROD root passes false until the separate activation step."
  type        = bool
  default     = false
  nullable    = false
}

variable "resources" {
  description = "Resource names by the keys of the alarm catalog (for example database_cluster). A group with a missing name is not created and is listed in the output."
  type        = map(string)
  nullable    = false
  validation {
    condition = length(var.resources) >= 1 && alltrue([for key, name in var.resources : trimspace(name) != "" && length(name) <= 255]) && length(setsubtract(keys(var.resources), distinct(flatten([
      for g in values(jsondecode(file("${path.module}/../../catalog/alarm-catalog.json")).groups) : concat(
        flatten([for a in values(g.alarms) : values(try(a.dimensions, {}))]), [for f in values(try(g.log_filters, {})) : f.log_group], values(try(g.detectors, {}))
      )
    ])))) == 0
    error_message = "resources may name only keys of infra/catalog/alarm-catalog.json, each with a value."
  }
}

variable "logs_key_arn" {
  description = "Logs-domain key of the anomaly detectors."
  type        = string
  nullable    = false
  validation {
    condition     = can(regex("^arn:aws:kms:${var.scope.region}:${var.scope.account_id}:key/[0-9a-f-]{36}$", var.logs_key_arn))
    error_message = "logs_key_arn must be a key ARN of the same account and Region."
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

variable "suppressor_alarm_name" {
  description = "Alarm that is in ALARM during an announced maintenance. It silences the actions, not the records. Null never silences."
  type        = string
  default     = null
  validation {
    condition     = var.suppressor_alarm_name == null ? true : startswith(var.suppressor_alarm_name, "${var.scope.project}-${var.scope.environment}-") && !strcontains(var.suppressor_alarm_name, "-alarm-group-") && !strcontains(var.suppressor_alarm_name, "-alarm-member-")
    error_message = "The suppressor is an own alarm of the project, never one of these groups or members."
  }
}
