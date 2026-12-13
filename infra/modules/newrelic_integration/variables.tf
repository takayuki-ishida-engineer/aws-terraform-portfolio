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
  description = "Required environment token (dev, stg, prod)."
  type        = string
  nullable    = false
  validation {
    condition     = contains(["dev", "stg", "prod"], var.environment)
    error_message = "environment must be dev, stg or prod."
  }
}

variable "newrelic_principal_arns" {
  description = "Required tenant-specific principals reviewed against New Relic AWS integration documentation."
  type        = set(string)
  nullable    = false
  validation {
    condition = try(
      length(var.newrelic_principal_arns) > 0 && alltrue([
        for arn in var.newrelic_principal_arns :
        can(regex("^arn:aws:iam::[0-9]{12}:(root|role/[A-Za-z0-9+=,.@_/-]{1,512})$", arn))
      ]), false
    )
    error_message = "Supply at least one reviewed New Relic AWS account root or role ARN."
  }
}

variable "newrelic_account_id" {
  description = "Required New Relic account ID. New Relic documents it as the sts:ExternalId of the integration role (docs.newrelic.com, connect AWS to New Relic infrastructure monitoring)."
  type        = string
  nullable    = false
  validation {
    condition     = can(regex("^[0-9]{4,12}$", var.newrelic_account_id))
    error_message = "newrelic_account_id must be the numeric New Relic account ID."
  }
}

variable "aws_regions" {
  description = "Required AWS regions to poll."
  type        = set(string)
  nullable    = false
  validation {
    condition     = length(var.aws_regions) >= 1 && alltrue([for r in var.aws_regions : can(regex("^[a-z]{2}(-[a-z]+)+-[0-9]$", r))])
    error_message = "aws_regions needs at least one AWS region."
  }
}

variable "polling_interval_seconds" {
  description = "API polling interval. 300 s balances freshness and AWS API cost for a portfolio-scale account (New Relic's documented polling intervals start at 60 s and lower values multiply CloudWatch calls)."
  type        = number
  default     = 300
  nullable    = false
  validation {
    condition     = contains([60, 300, 900, 1800, 3600], var.polling_interval_seconds)
    error_message = "polling_interval_seconds must be 60, 300, 900, 1800 or 3600."
  }
}

variable "service" {
  description = "APM application under watch (New Relic appName; the Kubernetes agents operator sets it to the workload name) and its thresholds."
  type = object({
    app_name           = string
    error_pct_warn     = optional(number, 2)
    error_pct_crit     = optional(number, 5)
    p95_latency_warn_s = optional(number, 0.5)
    p95_latency_crit_s = optional(number, 1)
  })
  nullable = false
  validation {
    condition     = can(regex("^[A-Za-z0-9][A-Za-z0-9 ._-]{1,62}$", var.service.app_name)) && var.service.error_pct_warn < var.service.error_pct_crit && var.service.p95_latency_warn_s < var.service.p95_latency_crit_s
    error_message = "service needs an application name and warning thresholds below critical thresholds."
  }
}

variable "runbook_url" {
  description = "Optional runbook URL shown in notifications."
  type        = string
  default     = null
  validation {
    condition     = var.runbook_url == null || can(regex("^https://", var.runbook_url))
    error_message = "runbook_url must be https."
  }
}

variable "tags" {
  description = "Additional AWS tags. project, env and managed come from the root provider default_tags."
  type        = map(string)
  default     = {}
}
