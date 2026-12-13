variable "expected_scope" {
  description = "Caller contract for the owning root (environment, partition, Region, account). Not authentication: the root restricts its provider."
  type = object({
    environment = string
    partition   = string
    region      = string
    account_id  = string
  })
  validation {
    condition     = contains(["dev", "stg", "prod"], var.expected_scope.environment) && var.expected_scope.partition == "aws" && can(regex("^[a-z]{2}(-[a-z]+)+-[0-9]$", var.expected_scope.region)) && can(regex("^[0-9]{12}$", var.expected_scope.account_id))
    error_message = "expected_scope needs environment dev|stg|prod, partition aws, a Region name and a 12-digit account ID."
  }
}

variable "name_prefix" {
  description = "<project>-<env> prefix (docs/deployment-configuration.md section 4)."
  type        = string
  validation {
    condition     = can(regex("^[a-z][a-z0-9-]{1,30}-(dev|stg|prod)$", var.name_prefix))
    error_message = "name_prefix must be <project>-<env> in lowercase with hyphens."
  }
}

variable "purpose" {
  description = "Short token naming this adapter instance (one adapter per destination, for example helix)."
  type        = string
  default     = "events"
  validation {
    condition     = can(regex("^[a-z][a-z0-9]{1,11}$", var.purpose))
    error_message = "purpose must be 2-12 lowercase letters or digits."
  }
}

variable "source_topic_arns" {
  description = "Existing SNS topics in the same account and Region whose notifications are forwarded (the shared alarm topic, the Alertmanager SNS receiver topic)."
  type        = set(string)
  validation {
    condition     = length(var.source_topic_arns) > 0 && length(var.source_topic_arns) <= 5 && alltrue([for arn in var.source_topic_arns : can(regex("^arn:aws:sns:${var.expected_scope.region}:${var.expected_scope.account_id}:[A-Za-z0-9_-]{1,256}$", arn))])
    error_message = "source_topic_arns needs 1-5 SNS topic ARNs in the expected account and Region."
  }
}

variable "destination" {
  description = <<-EOT
    Outgoing HTTPS endpoint. endpoint_url host must be listed in allowed_hosts.
    Generic mode alone uses auth_header_name and mapping_json (fields, severity_map,
    status_map, static). An empty object forwards the normalised event unchanged.
    Generic SecretString is the complete header value. Vendor modes require a
    same-account, same-region secret_arn registered outside Terraform (approach A).
    BMC uses Authorization and PagerDuty authenticates in the body.
  EOT
  type = object({
    delivery_mode      = optional(string, "generic")
    endpoint_url       = string
    allowed_hosts      = set(string)
    auth_header_name   = optional(string, "Authorization")
    secret_arn         = optional(string)
    secret_kms_key_arn = optional(string)
    mapping_json       = optional(string, "{}")
  })
  validation {
    condition = (
      can(regex("^https://[a-z0-9.-]+(:[0-9]{2,5})?(/[A-Za-z0-9._~/%-]*)?$", var.destination.endpoint_url)) &&
      try(contains(var.destination.allowed_hosts, regex("^https://([a-z0-9.-]+)", var.destination.endpoint_url)[0]), false) &&
      can(regex("^[A-Za-z0-9-]{1,64}$", var.destination.auth_header_name)) &&
      (var.destination.secret_arn == null || can(regex("^arn:aws:secretsmanager:${var.expected_scope.region}:${var.expected_scope.account_id}:secret:[A-Za-z0-9/_+=.@-]+$", var.destination.secret_arn))) &&
      can(jsondecode(var.destination.mapping_json))
    )
    error_message = "destination needs an https endpoint whose host is in allowed_hosts, a header name, an optional same-account secret ARN and valid mapping JSON."
  }
  validation {
    condition     = contains(["generic", "bmc_helix_v2", "pagerduty_v2"], var.destination.delivery_mode)
    error_message = "destination.delivery_mode must be generic, bmc_helix_v2 or pagerduty_v2."
  }
  validation {
    condition = var.destination.delivery_mode == "generic" ? true : try(
      var.destination.secret_arn != null &&
      var.destination.auth_header_name == "Authorization" &&
      length(keys(jsondecode(var.destination.mapping_json))) == 0,
      false
    )
    error_message = "Vendor event modes require a secret ARN, the default Authorization header setting and an empty mapping object."
  }
  validation {
    condition = var.destination.delivery_mode != "bmc_helix_v2" ? true : can(regex(
      "^https://[a-z0-9.-]+(:443)?/events-service/api/v2[.]0/events$",
      var.destination.endpoint_url
    ))
    error_message = "bmc_helix_v2 requires the HTTPS Helix v2 event ingestion endpoint on port 443."
  }
  validation {
    condition = var.destination.delivery_mode != "pagerduty_v2" ? true : (
      var.destination.endpoint_url == "https://events.pagerduty.com/v2/enqueue" &&
      contains(var.destination.allowed_hosts, "events.pagerduty.com")
    )
    error_message = "pagerduty_v2 requires the documented Events API v2 endpoint and its allowlisted host."
  }
}

variable "network" {
  description = "Private subnets for the forwarder (egress through NAT and the Network Firewall domain allowlist) and the VPC."
  type = object({
    vpc_id     = string
    subnet_ids = list(string)
  })
  validation {
    condition     = can(regex("^vpc-[0-9a-f]{8,17}$", var.network.vpc_id)) && length(var.network.subnet_ids) >= 1 && length(var.network.subnet_ids) <= 6
    error_message = "network needs a VPC ID and 1-6 subnet IDs."
  }
}

variable "lambda_artifact" {
  description = "Versioned ZIP of ops/lambdas/event_forwarder in the reviewed artifact bucket."
  type = object({
    s3_bucket         = string
    s3_key            = string
    s3_object_version = string
  })
}

variable "queue_kms_key_arn" {
  description = "Customer managed key for the queues; null uses SQS-managed SSE. A CMK also needs the SNS service allowed in its key policy."
  type        = string
  default     = null
}

variable "table_kms_key_arn" {
  description = "Customer managed key for the deduplication table; null uses the AWS owned key."
  type        = string
  default     = null
}

variable "dedupe_ttl_seconds" {
  description = "How long a delivered (dedupe_key, status) suppresses repeats. 3600 s covers alarm flapping without hiding a new incident the next day."
  type        = number
  default     = 3600
  validation {
    condition     = var.dedupe_ttl_seconds >= 300 && var.dedupe_ttl_seconds <= 86400
    error_message = "dedupe_ttl_seconds must be between 300 and 86400."
  }
}

variable "max_receive_count" {
  description = "Deliveries attempted before a message moves to the DLQ. 5 with a 180 s visibility gives about 15 minutes of retries for a vendor outage."
  type        = number
  default     = 5
  validation {
    condition     = var.max_receive_count >= 2 && var.max_receive_count <= 10
    error_message = "max_receive_count must be between 2 and 10."
  }
}

variable "http_timeout_seconds" {
  description = "Per-request timeout of the outgoing call; the Lambda timeout is 30 s for a batch."
  type        = number
  default     = 5
  validation {
    condition     = var.http_timeout_seconds >= 1 && var.http_timeout_seconds <= 10
    error_message = "http_timeout_seconds must be between 1 and 10."
  }
}

variable "alarm_topic_arn" {
  description = "Topic for the adapter's own alarms (DLQ, errors, permanent failures). It must not be one of source_topic_arns, so a failing adapter does not feed itself."
  type        = string
}

variable "log_retention_in_days" {
  description = "Log retention: 30 in DEV; 90 in STG and 365 in PROD by root override."
  type        = number
  default     = 30
}

variable "log_kms_key_arn" {
  description = "Optional CMK for the log group."
  type        = string
  default     = null
}

variable "tags" {
  description = "Extra tags."
  type        = map(string)
  default     = {}
}
