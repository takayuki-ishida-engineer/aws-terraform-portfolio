variable "scope" {
  description = "Owning scope from the context module. Not authentication: the root restricts its provider."
  type        = object({ project = string, environment = string, partition = string, account_id = string, region = string })
  nullable    = false
  validation {
    condition     = var.scope.partition == "aws" && contains(["dev", "stg", "prod"], var.scope.environment) && can(regex("^[a-z]([a-z0-9-]{0,8}[a-z0-9])?$", var.scope.project)) && can(regex("^[0-9]{12}$", var.scope.account_id)) && can(regex("^[a-z]{2}(-[a-z]+)+-[0-9]$", var.scope.region))
    error_message = "scope needs partition aws, environment dev, stg or prod, a project token, a 12-digit account ID and a Region name."
  }
}

variable "audit_bucket_name" {
  description = "Audit bucket of the storage root. Its policy must name this trail as a source."
  type        = string
  nullable    = false
  validation {
    condition     = var.audit_bucket_name == "${var.scope.project}-${var.scope.environment}-s3-audit"
    error_message = "Data events go only to the audit bucket of the same project and environment."
  }
}

variable "kms_key_arn" {
  description = "Logs-domain key of the audit bucket."
  type        = string
  nullable    = false
  validation {
    condition     = can(regex("^arn:aws:kms:${var.scope.region}:${var.scope.account_id}:key/[0-9a-f-]{36}$", var.kms_key_arn))
    error_message = "kms_key_arn must be a key ARN of the same account and Region."
  }
}

variable "sensitive_bucket_arns" {
  description = "Buckets with application data, State, truststores or evidence. The audit bucket itself is excluded, because recording its deliveries would loop."
  type        = set(string)
  nullable    = false
  validation {
    condition = length(var.sensitive_bucket_arns) >= 1 && alltrue([
      for a in var.sensitive_bucket_arns : startswith(a, "arn:aws:s3:::${var.scope.project}-${var.scope.environment}-s3-") && !endswith(a, "-s3-audit") && !endswith(a, "-s3-access-logs") && !strcontains(a, "*")
    ])
    error_message = "Name exact buckets of the project; the audit and access log buckets are not recorded."
  }
}

variable "operation_table_arns" {
  description = "Operations tables whose item access is recorded: the four tables of the operations root and the project's own -ddb- tables."
  type        = set(string)
  default     = []
  nullable    = false
  validation {
    condition     = alltrue([for a in var.operation_table_arns : can(regex("^arn:aws:dynamodb:${var.scope.region}:${var.scope.account_id}:table/(ops-(findings|operations|analysis|idempotency)|${var.scope.project}-${var.scope.environment}-ddb-[a-z0-9-]+)$", a))])
    error_message = "Use the exact operations table ARNs of this account and Region."
  }
}

variable "endpoint_activity_services" {
  description = "Services whose calls through the VPC endpoint are recorded, allowed and denied. Each further service adds one event per call."
  type        = set(string)
  default     = ["secretsmanager"]
  nullable    = false
  validation {
    condition     = length(setsubtract(var.endpoint_activity_services, ["cloudtrail", "ec2", "kms", "s3", "secretsmanager"])) == 0
    error_message = "Only cloudtrail, ec2, kms, s3 and secretsmanager are reviewed event sources for network activity."
  }
}

variable "logging_enabled" {
  description = "Starts the delivery. The PROD root passes false until the separate activation step."
  type        = bool
  default     = false
  nullable    = false
}
