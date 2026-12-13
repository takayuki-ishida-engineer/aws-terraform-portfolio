variable "name_prefix" {
  description = "Required <project>-<env> naming prefix."
  type        = string
  nullable    = false
  validation {
    condition     = can(regex("^[a-z][a-z0-9-]{0,18}[a-z0-9]$", var.name_prefix))
    error_message = "name_prefix must be 2-20 lowercase letters, digits or hyphens."
  }
}

variable "expected_scope" {
  description = "Account and Region used in ARNs and trust conditions."
  type = object({
    account_id = string
    region     = string
  })
  nullable = false
  validation {
    condition     = can(regex("^[0-9]{12}$", var.expected_scope.account_id)) && can(regex("^[a-z]{2}-[a-z]+-[0-9]$", var.expected_scope.region))
    error_message = "expected_scope needs a 12-digit account_id and a Region name."
  }
}

variable "newrelic_region" {
  description = "Explicit New Relic tenant region."
  type        = string
  nullable    = false
  validation {
    condition     = contains(["US", "EU"], var.newrelic_region)
    error_message = "Select US or EU for the New Relic tenant."
  }
}

variable "include_filters" {
  description = "Approved namespaces and metric names. An empty name set includes the entire namespace."
  type        = map(set(string))
  nullable    = false
  validation {
    condition = try(length(var.include_filters) > 0 && alltrue([
      for namespace, metrics in var.include_filters :
      contains([
        "AWS/ApplicationELB", "AWS/NetworkELB", "AWS/ApiGateway", "AWS/DynamoDB",
        "AWS/Lambda", "AWS/RDS", "AWS/Kafka", "AWS/NATGateway",
      ], namespace) && alltrue([for name in metrics : name != "" && trimspace(name) == name])
    ]), false)
    error_message = "Supply approved namespaces with exact nonblank metric names or empty sets."
  }
}

variable "backup_bucket_arn" {
  description = "Existing S3 bucket ARN for failed-record backup (bucket owned by its own module)."
  type        = string
  nullable    = false
  validation {
    condition     = can(regex("^arn:aws:s3:::[a-z0-9][a-z0-9.-]{1,61}[a-z0-9]$", var.backup_bucket_arn))
    error_message = "backup_bucket_arn must be an S3 bucket ARN."
  }
}

variable "kms_key_arn" {
  description = "Customer managed KMS key ARN for stream SSE, the backup objects and the delivery log group."
  type        = string
  nullable    = false
  validation {
    condition     = can(regex("^arn:aws:kms:${var.expected_scope.region}:${var.expected_scope.account_id}:key/[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$", var.kms_key_arn))
    error_message = "kms_key_arn must be a KMS key ARN."
  }
}

variable "license_secret_arn" {
  description = "Metadata ARN of the externally registered New Relic license secret."
  type        = string
  nullable    = false
  validation {
    condition     = can(regex("^arn:aws:secretsmanager:${var.expected_scope.region}:${var.expected_scope.account_id}:secret:[A-Za-z0-9/_+=.@-]+$", var.license_secret_arn))
    error_message = "license_secret_arn must be a Secrets Manager secret ARN."
  }
}

variable "license_secret_kms_key_arn" {
  description = "Optional license secret CMK. Null selects the AWS-managed Secrets Manager key."
  type        = string
  default     = null
  validation {
    condition = var.license_secret_kms_key_arn == null ? true : (
      var.license_secret_arn != null &&
      can(regex("^arn:aws:kms:${var.expected_scope.region}:${var.expected_scope.account_id}:key/[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$", var.license_secret_kms_key_arn))
    )
    error_message = "A secret CMK requires a destination secret and an in-scope key ARN."
  }
}

variable "tags" {
  description = "Additional non-secret tags."
  type        = map(string)
  default     = {}
  nullable    = false
}
