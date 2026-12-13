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

variable "metrics_source" {
  description = "Required Prometheus source. kind amp: the AMP workspace query URL (https://aps-workspaces.<region>.amazonaws.com/workspaces/<id>) read with SigV4 through the Grafana workspace role (no key; the AMP plugin type is required for role assumption). kind in_cluster: the in-cluster Prometheus service URL (self-managed Grafana in the same cluster)."
  type = object({
    kind   = string
    url    = string
    region = optional(string)
  })
  nullable = false
  validation {
    condition     = (var.metrics_source.kind == "amp" && can(regex("^https://aps-workspaces\\.[a-z0-9-]+\\.amazonaws\\.com/workspaces/ws-[a-z0-9-]+/?$", var.metrics_source.url)) && var.metrics_source.region != null) || (var.metrics_source.kind == "in_cluster" && can(regex("^https?://[a-z0-9.-]+\\.svc(\\.cluster\\.local)?(:[0-9]+)?(/.*)?$", var.metrics_source.url)))
    error_message = "metrics_source must be an AMP workspace URL with region (kind amp) or an in-cluster service URL (kind in_cluster)."
  }
  validation {
    condition = var.metrics_source.kind != "amp" ? true : try(
      regex("^https://aps-workspaces\\.([a-z0-9-]+)\\.amazonaws\\.com/workspaces/ws-[a-z0-9-]+/?$", var.metrics_source.url)[0] == var.metrics_source.region,
      false
    )
    error_message = "AMP metrics_source.region must match the Region in the AMP workspace URL."
  }
}

variable "sns_topic_arn" {
  description = "Optional SNS topic for notifications (Amazon Managed Grafana publishes with its workspace role; the topic is the encrypted alarm topic of the observability root). null keeps notifications on the Grafana default contact point."
  type        = string
  default     = null
  validation {
    condition     = var.sns_topic_arn == null || can(regex("^arn:aws:sns:[a-z0-9-]+:[0-9]{12}:[A-Za-z0-9_-]{1,256}$", var.sns_topic_arn))
    error_message = "sns_topic_arn must be an SNS topic ARN."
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
