variable "name_prefix" {
  description = "Required <project>-<env> naming prefix."
  type        = string
  nullable    = false
  validation {
    condition     = can(regex("^[a-z][a-z0-9-]{0,18}[a-z0-9]$", var.name_prefix))
    error_message = "name_prefix must be 2-20 lowercase letters, digits or hyphens."
  }
}

variable "purpose" {
  description = "Abbreviated purpose token: siem, logs or nr-metrics."
  type        = string
  nullable    = false
  validation {
    condition     = contains(["siem", "logs", "nr-metrics"], var.purpose)
    error_message = "purpose must be siem, logs or nr-metrics."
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

variable "destination" {
  description = "Firehose destination type: splunk (Splunk Enterprise Security / Splunk log analytics), http_endpoint (New Relic metrics, Datadog and other HTTP endpoint partners) or opensearchserverless (log_analytics = amazon_opensearch, a TIMESERIES collection)."
  type        = string
  nullable    = false
  validation {
    condition     = contains(["splunk", "http_endpoint", "opensearchserverless"], var.destination)
    error_message = "destination must be splunk, http_endpoint or opensearchserverless."
  }
}

variable "opensearch_serverless" {
  description = "OpenSearch Serverless log analytics collection (opensearch_serverless_collection outputs) and the private subnets / security groups for Firehose VPC delivery. The collection's data access policy must list the Firehose role as a writer."
  type = object({
    collection_arn             = string
    collection_endpoint        = string
    index_name                 = string
    subnet_ids                 = set(string)
    security_group_ids         = set(string)
    buffering_size_mib         = optional(number, 5)
    buffering_interval_seconds = optional(number, 300)
  })
  default = null
  validation {
    condition = var.opensearch_serverless == null || try(
      can(regex("^arn:aws:aoss:[a-z0-9-]+:[0-9]{12}:collection/[a-z0-9]{3,40}$", var.opensearch_serverless.collection_arn)) &&
      can(regex("^https://[a-z0-9]+\\.[a-z0-9-]+\\.aoss\\.amazonaws\\.com$", var.opensearch_serverless.collection_endpoint)) &&
      can(regex("^[a-z0-9][a-z0-9._-]{0,254}$", var.opensearch_serverless.index_name)) &&
      length(var.opensearch_serverless.subnet_ids) >= 1 && length(var.opensearch_serverless.subnet_ids) <= 16 &&
      length(var.opensearch_serverless.security_group_ids) >= 1 && length(var.opensearch_serverless.security_group_ids) <= 5 &&
      alltrue([for id in var.opensearch_serverless.subnet_ids : can(regex("^subnet-([0-9a-f]{8}|[0-9a-f]{17})$", id))]) &&
      alltrue([for id in var.opensearch_serverless.security_group_ids : can(regex("^sg-([0-9a-f]{8}|[0-9a-f]{17})$", id))]) &&
      var.opensearch_serverless.buffering_size_mib >= 1 && var.opensearch_serverless.buffering_size_mib <= 100 &&
      var.opensearch_serverless.buffering_interval_seconds >= 0 && var.opensearch_serverless.buffering_interval_seconds <= 900,
    false)
    error_message = "opensearch_serverless needs a collection ARN and an https aoss endpoint, a lowercase index name, 1-16 subnets, 1-5 security groups, 1-100 MiB and 0-900 seconds buffering."
  }
}

variable "splunk" {
  description = "Splunk HEC settings. The HEC token is read from destination_secret_arn."
  type = object({
    hec_endpoint               = string
    hec_endpoint_type          = optional(string, "Raw")
    hec_acknowledgment_timeout = optional(number, 600)
  })
  default = null
  validation {
    condition     = var.splunk == null || (startswith(try(var.splunk.hec_endpoint, ""), "https://") && contains(["Raw", "Event"], try(var.splunk.hec_endpoint_type, "")) && try(var.splunk.hec_acknowledgment_timeout >= 180 && var.splunk.hec_acknowledgment_timeout <= 600, false))
    error_message = "splunk.hec_endpoint must be https, hec_endpoint_type Raw or Event, and hec_acknowledgment_timeout 180-600 seconds."
  }
}

variable "http_endpoint" {
  description = "HTTP endpoint partner settings. The vendor-documented URL is supplied by the root; the access key is read from destination_secret_arn."
  type = object({
    url                        = string
    name                       = string
    buffering_size_mib         = optional(number, 4)
    buffering_interval_seconds = optional(number, 60)
    common_attributes          = optional(map(string), {})
  })
  default = null
  validation {
    condition     = var.http_endpoint == null || (can(regex("^https://[a-z0-9.-]+(/[A-Za-z0-9._/-]*)?$", try(var.http_endpoint.url, ""))) && !strcontains(try(var.http_endpoint.url, ""), "?"))
    error_message = "http_endpoint.url must be an https URL without a query string (credentials never go in the URL)."
  }
  validation {
    condition     = var.http_endpoint == null || try(var.http_endpoint.buffering_size_mib >= 1 && var.http_endpoint.buffering_size_mib <= 64 && var.http_endpoint.buffering_interval_seconds >= 0 && var.http_endpoint.buffering_interval_seconds <= 900, false)
    error_message = "http_endpoint buffering must be 1-64 MiB and 0-900 seconds."
  }
}

variable "destination_secret_arn" {
  description = "Secrets Manager secret ARN (metadata from the secrets_manager module) holding the HEC token or HTTP endpoint key. Its value is registered outside Terraform. Required for splunk and http_endpoint; null for opensearchserverless (IAM authentication)."
  type        = string
  default     = null
  validation {
    condition     = var.destination_secret_arn == null || can(regex("^arn:aws:secretsmanager:${var.expected_scope.region}:${var.expected_scope.account_id}:secret:[A-Za-z0-9/_+=.@-]+$", var.destination_secret_arn))
    error_message = "destination_secret_arn must be a Secrets Manager secret ARN."
  }
}

variable "destination_secret_kms_key_arn" {
  description = "Optional same-scope secret CMK. Null uses AWS-managed encryption for metrics and the transport CMK for legacy secrets."
  type        = string
  default     = null
  validation {
    condition = var.destination_secret_kms_key_arn == null ? true : (
      var.destination_secret_arn != null &&
      can(regex("^arn:aws:kms:${var.expected_scope.region}:${var.expected_scope.account_id}:key/[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$", var.destination_secret_kms_key_arn))
    )
    error_message = "A secret CMK requires a destination secret and an in-scope key ARN."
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

variable "decompress_cloudwatch_logs" {
  description = "Use the built-in Decompression and CloudWatchLogProcessing processors for subscription-filter payloads."
  type        = bool
  default     = true
  nullable    = false
}

variable "retry_duration_seconds" {
  description = "Destination retry duration."
  type        = number
  default     = 300
  nullable    = false
  validation {
    condition     = var.retry_duration_seconds >= 0 && var.retry_duration_seconds <= 7200
    error_message = "retry_duration_seconds must be 0-7200."
  }
}

variable "log_retention_days" {
  description = "Retention of the Firehose delivery log group."
  type        = number
  default     = 30
  nullable    = false
}

variable "log_group_subscriptions" {
  description = "CloudWatch Logs log groups forwarded to the stream (key = short purpose)."
  type = map(object({
    log_group_name = string
    filter_pattern = optional(string, "")
  }))
  default  = {}
  nullable = false
  validation {
    condition     = length(var.log_group_subscriptions) <= 50 && alltrue([for k in keys(var.log_group_subscriptions) : can(regex("^[a-z0-9-]{1,32}$", k))])
    error_message = "log_group_subscriptions keys must be short lowercase tokens (at most 50 entries)."
  }
  validation {
    condition = try(
      length(distinct([for s in var.log_group_subscriptions : s.log_group_name])) == length(var.log_group_subscriptions) &&
      alltrue([for s in var.log_group_subscriptions :
        trimspace(s.log_group_name) != "" && s.log_group_name != local.names.log_group
      ]), false
    )
    error_message = "Source log groups must be nonblank, unique and distinct from the delivery log group."
  }
}

variable "tags" {
  description = "Additional non-secret tags."
  type        = map(string)
  default     = {}
  nullable    = false
}

variable "permissions_boundary_arn" {
  description = "Permissions boundary of both delivery roles (class service of the permissions_boundaries module). Null keeps the role without a ceiling."
  type        = string
  default     = null
  validation {
    condition     = var.permissions_boundary_arn == null ? true : can(regex("^arn:aws:iam::[0-9]{12}:policy/[A-Za-z0-9+=,.@_/-]+$", var.permissions_boundary_arn))
    error_message = "permissions_boundary_arn must be a customer managed policy ARN."
  }
}
