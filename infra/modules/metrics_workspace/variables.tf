variable "scope" {
  description = "Owning scope from the context module. Not authentication: the root restricts its provider."
  type        = object({ project = string, environment = string, partition = string, account_id = string, region = string })
  nullable    = false
  validation {
    condition     = var.scope.partition == "aws" && contains(["dev", "stg", "prod"], var.scope.environment) && can(regex("^[a-z]([a-z0-9-]{0,8}[a-z0-9])?$", var.scope.project)) && can(regex("^[0-9]{12}$", var.scope.account_id)) && can(regex("^[a-z]{2}(-[a-z]+)+-[0-9]$", var.scope.region))
    error_message = "scope needs partition aws, environment dev, stg or prod, a project token, a 12-digit account ID and a Region name."
  }
}

variable "workspace" {
  description = "Metrics store: keys of the data and logs domains and the days that samples stay. Null keeps the metrics in the cluster only."
  type        = object({ data_key_arn = string, logs_key_arn = string, retention_days = optional(number, 150) })
  default     = null
  validation {
    condition = var.workspace == null ? true : (
      alltrue([for k in [var.workspace.data_key_arn, var.workspace.logs_key_arn] : can(regex("^arn:aws:kms:${var.scope.region}:${var.scope.account_id}:key/[0-9a-f-]{36}$", k))]) &&
      var.workspace.data_key_arn != var.workspace.logs_key_arn && var.workspace.retention_days >= 30 && var.workspace.retention_days <= 1095 && floor(var.workspace.retention_days) == var.workspace.retention_days
    )
    error_message = "workspace needs two different keys of the same account and Region and 30 to 1095 days."
  }
}

variable "trace_collector" {
  description = "Identity of the ADOT collector for X-Ray. Only in the AWS native profile; null in the Datadog profile."
  type        = object({ cluster_name = string, namespace = string, service_account = string, permissions_boundary_arn = string })
  default     = null
  validation {
    condition = var.trace_collector == null ? true : (
      can(regex("^[A-Za-z0-9][A-Za-z0-9_-]{0,99}$", var.trace_collector.cluster_name)) && !contains(["default", "kube-system"], var.trace_collector.namespace) &&
      var.trace_collector.service_account != "default" && can(regex("^arn:aws:iam::${var.scope.account_id}:policy/[A-Za-z0-9+=,.@_/-]+$", var.trace_collector.permissions_boundary_arn))
    )
    error_message = "trace_collector needs an own namespace and service account and a boundary of this account."
  }
}
