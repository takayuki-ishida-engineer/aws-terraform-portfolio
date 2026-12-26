variable "scope" {
  description = "Owning scope from the context module. Not authentication: the root restricts its provider."
  type        = object({ project = string, environment = string, partition = string, account_id = string, region = string })
  nullable    = false
  validation {
    condition     = var.scope.partition == "aws" && contains(["dev", "stg", "prod"], var.scope.environment) && can(regex("^[a-z]([a-z0-9-]{0,8}[a-z0-9])?$", var.scope.project)) && can(regex("^[0-9]{12}$", var.scope.account_id)) && can(regex("^[a-z]{2}(-[a-z]+)+-[0-9]$", var.scope.region))
    error_message = "scope needs partition aws, environment dev, stg or prod, a project token, a 12-digit account ID and a Region name."
  }
}

variable "vpc_id" {
  description = "VPC whose traffic and DNS queries are recorded."
  type        = string
  nullable    = false
  validation {
    condition     = can(regex("^vpc-([0-9a-f]{8}|[0-9a-f]{17})$", var.vpc_id))
    error_message = "vpc_id must be a VPC ID."
  }
}

variable "flow_log_bucket_arn" {
  description = "network-logs bucket of the storage root (s3_purpose_buckets with the log_delivery writer)."
  type        = string
  nullable    = false
  validation {
    condition     = var.flow_log_bucket_arn == "arn:aws:s3:::${var.scope.project}-${var.scope.environment}-s3-network-logs"
    error_message = "Flow logs go only to the network-logs bucket of the same project and environment."
  }
}

variable "query_logs" {
  description = "Query log group: finite retention and the logs-domain key."
  type        = object({ retention_in_days = optional(number, 90), kms_key_arn = string })
  nullable    = false
  validation {
    condition     = can(regex("^arn:aws:kms:${var.scope.region}:${var.scope.account_id}:key/[0-9a-f-]{36}$", var.query_logs.kms_key_arn)) && (var.scope.environment == "dev" || var.query_logs.retention_in_days >= 90)
    error_message = "Query logs need a key of the same account and Region and at least 90 days outside DEV."
  }
}
