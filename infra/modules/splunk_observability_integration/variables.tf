variable "project" {
  description = "Required project token. Names are <project>-<env>-<type>[-<purpose>]; namespaces are <project>-app and <project>-data."
  type        = string
  nullable    = false
  validation {
    condition     = can(regex("^[a-z][a-z0-9-]{0,14}[a-z0-9]$", var.project))
    error_message = "project must be lowercase letters, digits or hyphens."
  }
}

variable "environment" {
  description = "Required environment token (dev, stg, prod); the deployment.environment APM dimension."
  type        = string
  nullable    = false
  validation {
    condition     = contains(["dev", "stg", "prod"], var.environment)
    error_message = "environment must be dev, stg or prod."
  }
}

variable "aws_regions" {
  description = "Required AWS regions to sync."
  type        = set(string)
  nullable    = false
  validation {
    condition     = length(var.aws_regions) >= 1 && alltrue([for r in var.aws_regions : can(regex("^[a-z]{2}(-[a-z]+)+-[0-9]$", r))])
    error_message = "aws_regions needs at least one AWS region."
  }
}

variable "poll_rate_seconds" {
  description = "CloudWatch poll rate. 300 s matches the basic CloudWatch resolution of most namespaces and keeps GetMetricData cost low."
  type        = number
  default     = 300
  nullable    = false
  validation {
    condition     = var.poll_rate_seconds >= 60 && var.poll_rate_seconds <= 600
    error_message = "poll_rate_seconds must be 60-600."
  }
}

variable "namespaces" {
  description = "AWS namespaces synced (others excluded), limited to services the portfolio runs."
  type        = set(string)
  default     = ["AWS/ApplicationELB", "AWS/NetworkELB", "AWS/ApiGateway", "AWS/RDS", "AWS/DynamoDB", "AWS/Lambda", "AWS/Kafka", "AWS/NATGateway"]
  nullable    = false
}

variable "service" {
  description = "APM service under watch (service.name of the Splunk OpenTelemetry instrumentation) and thresholds."
  type = object({
    name               = string
    error_pct_warn     = optional(number, 2)
    error_pct_crit     = optional(number, 5)
    p90_latency_warn_s = optional(number, 0.5)
    p90_latency_crit_s = optional(number, 1)
  })
  nullable = false
  validation {
    condition     = can(regex("^[a-z][a-z0-9-]{1,62}$", var.service.name)) && var.service.error_pct_warn < var.service.error_pct_crit && var.service.p90_latency_warn_s < var.service.p90_latency_crit_s
    error_message = "service needs a lowercase name and warning thresholds below critical thresholds."
  }
}

variable "notifications" {
  description = "Detector notification targets in the provider's documented string form (for example \"Email,team@example.com\" or a PagerDuty / Slack integration ID configured in Splunk Observability Cloud)."
  type        = list(string)
  default     = []
  nullable    = false
}

variable "tags" {
  description = "Additional AWS tags. project, env and managed come from the root provider default_tags."
  type        = map(string)
  default     = {}
}
