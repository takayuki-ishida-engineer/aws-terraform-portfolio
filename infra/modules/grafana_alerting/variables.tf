variable "project" {
  description = "Required project token."
  type        = string
  nullable    = false
  validation {
    condition     = can(regex("^[a-z][a-z0-9-]{0,14}[a-z0-9]$", var.project))
    error_message = "project must be lowercase letters, digits or hyphens."
  }
}

variable "environment" {
  description = "Required environment token (dev, stg, prod)."
  type        = string
  nullable    = false
  validation {
    condition     = contains(["dev", "stg", "prod"], var.environment)
    error_message = "environment must be dev, stg or prod."
  }
}

variable "expected_scope" {
  description = "Explicit workload scope; must match the environment and selected AMP scope."
  type        = object({ environment = string, partition = string, region = string, account_id = string })
  nullable    = false
  validation {
    condition     = try(var.expected_scope.environment == var.environment && contains(["dev", "stg", "prod"], var.expected_scope.environment) && var.expected_scope.partition == "aws" && var.expected_scope.region == "ca-central-1" && can(regex("^[0-9]{12}$", var.expected_scope.account_id)) && var.expected_scope.account_id != "000000000000", false)
    error_message = "Expected scope must identify dev/stg/prod, aws, ca-central-1 and an explicit 12-digit account."
  }
}

variable "visualization" {
  type     = string
  nullable = false
  validation {
    condition     = contains(["self_managed_grafana", "amazon_managed_grafana"], var.visualization)
    error_message = "Require a canonical Grafana visualization."
  }
}

variable "metrics_storage" {
  type     = string
  nullable = false
  validation {
    condition     = contains(["self_managed_prometheus", "amazon_managed_prometheus"], var.metrics_storage)
    error_message = "Require a canonical Prometheus metrics backend."
  }
}

variable "metrics_source" {
  description = "Selected same-scope AMP query endpoint or same-cluster Prometheus Service."
  type = object({
    kind          = string
    url           = string
    region        = optional(string)
    workspace_arn = optional(string)
  })
  nullable = false
}

variable "sns_topic_arn" {
  description = "Reserved for a separately approved notification binding."
  type        = string
  default     = null
  validation {
    condition     = var.sns_topic_arn == null
    error_message = "SNS_NOTIFICATION_BINDING_PENDING: publishing and route ownership require separate approval."
  }
}

variable "thresholds" {
  description = "Alert thresholds on Istio standard metrics of the application workload."
  type = object({
    error_ratio    = optional(number, 0.05)
    p95_latency_ms = optional(number, 1000)
    for_duration   = optional(string, "10m")
  })
  default  = {}
  nullable = false
  validation {
    condition     = var.thresholds.error_ratio > 0 && var.thresholds.error_ratio < 1 && var.thresholds.p95_latency_ms > 0 && can(regex("^[0-9]+[smh]$", var.thresholds.for_duration))
    error_message = "thresholds needs a 0-1 error ratio, a positive latency and a duration like 10m."
  }
}
