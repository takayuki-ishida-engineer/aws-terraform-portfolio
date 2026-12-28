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
  description = "Whether the pipe runs. The PROD root passes false until the separate activation step."
  type        = bool
  default     = false
  nullable    = false
}

variable "operations_key_arn" {
  description = "Operations-domain key of topic, queues and bus."
  type        = string
  nullable    = false
  validation {
    condition     = can(regex("^arn:aws:kms:${var.scope.region}:${var.scope.account_id}:key/[0-9a-f-]{36}$", var.operations_key_arn))
    error_message = "operations_key_arn must be a key ARN of the same account and Region."
  }
}

variable "sender" {
  description = "Pod Identity of the Alertmanager."
  type        = object({ cluster_name = string, namespace = string, service_account = string, permissions_boundary_arn = string })
  nullable    = false
  validation {
    condition     = can(regex("^[A-Za-z0-9][A-Za-z0-9_-]{0,99}$", var.sender.cluster_name)) && !contains(["default", "kube-system"], var.sender.namespace) && var.sender.service_account != "default" && can(regex("^arn:aws:iam::${var.scope.account_id}:policy/[A-Za-z0-9+=,.@_/-]+$", var.sender.permissions_boundary_arn))
    error_message = "sender needs an own namespace and service account and a boundary of this account."
  }
}

variable "service_boundary_arn" {
  description = "Service boundary of the permissions_boundaries module for the pipe."
  type        = string
  nullable    = false
  validation {
    condition     = can(regex("^arn:aws:iam::${var.scope.account_id}:policy/[A-Za-z0-9+=,.@_/-]+$", var.service_boundary_arn))
    error_message = "service_boundary_arn must be a policy of this account."
  }
}

variable "event_bus_name" {
  description = "Operations bus."
  type        = string
  nullable    = false
  validation {
    condition     = startswith(var.event_bus_name, "${var.scope.project}-${var.scope.environment}-")
    error_message = "event_bus_name must be the operations bus of the same project and environment."
  }
}

variable "topic_arn" {
  description = "Operations topic for the alarm about the route itself."
  type        = string
  nullable    = false
  validation {
    condition     = can(regex("^arn:aws:sns:${var.scope.region}:${var.scope.account_id}:${var.scope.project}-${var.scope.environment}-[a-z0-9-]+$", var.topic_arn))
    error_message = "topic_arn must be a topic of the same project and environment."
  }
}
