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
  description = "Whether schedules, rules and alarm actions work. The PROD root passes false until the separate activation step."
  type        = bool
  default     = false
  nullable    = false
}

variable "artifact" {
  description = "Reviewed ZIP: the functions, infra/catalog/log-queries.json and the release index, without tests."
  type        = object({ s3_bucket = string, s3_key = string, s3_object_version = string })
  nullable    = false
}

variable "release_index_sha256" {
  description = "Digest of release-index.json in the artifact."
  type        = string
  nullable    = false
  validation {
    condition     = can(regex("^[0-9a-f]{64}$", var.release_index_sha256))
    error_message = "release_index_sha256 must be a SHA-256 value."
  }
}

variable "keys" {
  description = "Keys: operations (tables, bus, topic, queue), logs (log groups) and response (table of the threat response with the requests)."
  type        = object({ operations = string, logs = string, response = string })
  nullable    = false
  validation {
    condition     = alltrue([for k in values(var.keys) : can(regex("^arn:aws:kms:${var.scope.region}:${var.scope.account_id}:key/[0-9a-f-]{36}$", k))])
    error_message = "keys must be key ARNs of the same account and Region."
  }
}

variable "log_group_arns" {
  description = "Log groups by the names used in infra/catalog/log-queries.json."
  type        = object({ api_access = string, kubernetes_events = string })
  nullable    = false
  validation {
    condition     = alltrue([for arn in values(var.log_group_arns) : can(regex("^arn:aws:logs:${var.scope.region}:${var.scope.account_id}:log-group:[A-Za-z0-9_./#-]{1,512}$", arn))])
    error_message = "log_group_arns must name exact log groups of the same account and Region, without the suffix :*."
  }
}

variable "event_bus_name" {
  description = "Operations bus. Its intake turns a signal into one record."
  type        = string
  nullable    = false
  validation {
    condition     = startswith(var.event_bus_name, "${var.scope.project}-${var.scope.environment}-")
    error_message = "event_bus_name must be the operations bus of the same project and environment."
  }
}

variable "topic_arn" {
  description = "Operations topic. Its policy must name the role role-sec-ops-summary."
  type        = string
  nullable    = false
  validation {
    condition     = can(regex("^arn:aws:sns:${var.scope.region}:${var.scope.account_id}:${var.scope.project}-${var.scope.environment}-[a-z0-9-]+$", var.topic_arn))
    error_message = "topic_arn must be a topic of the same project and environment."
  }
}

variable "failure_queue_arn" {
  description = "Queue that keeps Inspector events after two failed tries. Only people read it."
  type        = string
  nullable    = false
  validation {
    condition     = can(regex("^arn:aws:sqs:${var.scope.region}:${var.scope.account_id}:${var.scope.project}-${var.scope.environment}-[a-z0-9-]+$", var.failure_queue_arn))
    error_message = "failure_queue_arn must be a queue of the same project and environment."
  }
}
