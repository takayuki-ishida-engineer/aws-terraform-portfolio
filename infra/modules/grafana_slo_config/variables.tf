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

variable "metrics_datasource" {
  description = "Existing scoped PromQL data source in the target Grafana organization."
  type = object({
    uid  = string
    type = string
  })
  nullable = false
  validation {
    condition = try(
      trimspace(var.metrics_datasource.uid) != "" &&
      trimspace(var.metrics_datasource.type) != "" &&
      contains(["prometheus", "grafana-amazonprometheus-datasource"], var.metrics_datasource.type),
      false
    )
    error_message = "Provide a nonblank UID and a supported Prometheus or AMP data source type."
  }
}
