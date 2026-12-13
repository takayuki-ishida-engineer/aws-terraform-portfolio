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

variable "metric_stream" {
  description = "AWS account and region, New Relic tenant region, approved metrics and delivery metadata."
  type = object({
    account_id                 = string
    region                     = string
    newrelic_region            = string
    include_filters            = map(set(string))
    backup_bucket_arn          = string
    kms_key_arn                = string
    license_secret_arn         = string
    license_secret_kms_key_arn = optional(string)
  })
  nullable = false
  validation {
    condition = try(
      var.aws_regions == toset([var.metric_stream.region]) &&
      can(regex("^[a-z]{2}-[a-z]+-[0-9]$", var.metric_stream.region)) &&
      contains(["US", "EU"], var.metric_stream.newrelic_region), false
    )
    error_message = "Select one matching AWS region for inventory and streaming and an explicit US or EU tenant."
  }
}

variable "polling_interval_seconds" {
  description = "Fixed VPC inventory interval in seconds."
  type        = number
  default     = 900
  nullable    = false
  validation {
    condition     = var.polling_interval_seconds == 900
    error_message = "VPC inventory polling requires 900 seconds."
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
