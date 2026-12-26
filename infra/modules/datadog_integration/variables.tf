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
  description = "Required environment token (dev, stg, prod); used as the Datadog env tag."
  type        = string
  nullable    = false
  validation {
    condition     = contains(["dev", "stg", "prod"], var.environment)
    error_message = "environment must be dev, stg or prod."
  }
}

variable "apm_enabled" {
  description = "Manage the portfolio APM and Kubernetes monitors and AWS metrics integration. Existing default remains true; SIEM-only candidates set false."
  type        = bool
  default     = true
  nullable    = false
}

variable "logs_index_enabled" {
  description = "Manage the existing general-purpose environment logs index. Independent of Cloud SIEM detection and its product-specific security index."
  type        = bool
  default     = true
  nullable    = false
  validation {
    condition     = var.apm_enabled || var.logs_index_enabled || var.cspm || var.cloud_siem
    error_message = "At least one Datadog capability must be requested."
  }
}

variable "aws" {
  description = "Required AWS side. account_id and regions are this environment's; APM, CSPM or Security Lake requires datadog_principal_arns for the Datadog AWS principal for the organization's Datadog site, as shown on the Datadog AWS manual-setup page for that site (it differs per site, so it is an input, never a default)."
  type = object({
    account_id             = string
    regions                = set(string)
    datadog_principal_arns = optional(set(string), [])
  })
  nullable = false
  validation {
    condition     = can(regex("^[0-9]{12}$", var.aws.account_id)) && length(var.aws.regions) >= 1 && alltrue([for r in var.aws.regions : can(regex("^[a-z]{2}(-[a-z]+)+-[0-9]$", r))])
    error_message = "aws needs a 12-digit account ID and at least one region."
  }
  validation {
    condition = !(var.apm_enabled || var.cspm) ? true : try(
      length(var.aws.datadog_principal_arns) > 0 && alltrue([
        for a in var.aws.datadog_principal_arns :
        can(regex("^arn:aws:iam::[0-9]{12}:(root|role/[A-Za-z0-9+=,.@_/-]{1,512})$", a))
      ]), false
    )
    error_message = "APM and CSPM require documented Datadog IAM principal ARNs."
  }
}

variable "metric_namespaces" {
  description = "CloudWatch namespaces Datadog polls. Limited to the services this portfolio runs, which keeps GetMetricData cost bounded (Datadog charges nothing extra; AWS bills GetMetricData)."
  type        = set(string)
  default     = ["AWS/ApplicationELB", "AWS/NetworkELB", "AWS/ApiGateway", "AWS/RDS", "AWS/DynamoDB", "AWS/Lambda", "AWS/Kafka", "AWS/Firehose", "AWS/Redshift-Serverless", "AWS/NATGateway", "AWS/EKS"]
  nullable    = false
}

variable "cspm" {
  description = "Cloud Security Management resource scanning (resources_config). Needs the SecurityAudit managed policy on the role; off by default because it widens the role and has its own Datadog cost."
  type        = bool
  default     = false
  nullable    = false
}

variable "logs" {
  description = "Logs index of this environment. Logs arrive through the existing Firehose forwarder (log_stream_forwarder), not the Datadog Lambda forwarder. retention_days: Standard-tier days (allowed values depend on the Datadog contract); daily_limit bounds ingestion cost."
  type = object({
    retention_days      = optional(number, 15)
    daily_limit         = optional(number, 10000000)
    warning_threshold   = optional(number, 80)
    exclusion_debug_hit = optional(number, 0.9)
  })
  default  = {}
  nullable = false
  validation {
    condition     = var.logs.retention_days >= 3 && var.logs.retention_days <= 90 && var.logs.daily_limit >= 1 && var.logs.warning_threshold >= 50 && var.logs.warning_threshold <= 99 && var.logs.exclusion_debug_hit >= 0 && var.logs.exclusion_debug_hit <= 1
    error_message = "logs needs 3-90 retention days, a positive daily limit, a 50-99 warning threshold and a 0-1 debug sample rate."
  }
}

variable "service" {
  description = "APM service under watch. name is the Kubernetes workload (<project>-sample-api); span is the root span of the Java tracer (servlet.request for servlet / Spring MVC). Thresholds follow the portfolio SLO candidates: error ratio and p95 latency."
  type = object({
    name               = string
    span               = optional(string, "servlet.request")
    error_ratio_warn   = optional(number, 0.02)
    error_ratio_crit   = optional(number, 0.05)
    p95_latency_warn_s = optional(number, 0.5)
    p95_latency_crit_s = optional(number, 1)
  })
  default = null
  validation {
    condition = var.service == null ? !var.apm_enabled : try(
      can(regex("^[a-z][a-z0-9-]{1,62}$", var.service.name)) &&
      var.service.error_ratio_warn < var.service.error_ratio_crit &&
      var.service.p95_latency_warn_s < var.service.p95_latency_crit_s,
      false
    )
    error_message = "APM requires service; when supplied, service needs a lowercase name and warning thresholds below critical thresholds."
  }
}

variable "notify" {
  description = "Notification handles appended to monitor and signal messages (for example @pagerduty-<service> once the PagerDuty integration is set up in Datadog, or @slack-<channel>). Handles are configured in Datadog; no key is passed here."
  type        = list(string)
  default     = []
  nullable    = false
  validation {
    condition     = alltrue([for h in var.notify : can(regex("^@[A-Za-z0-9._@-]{2,120}$", h))])
    error_message = "notify entries must be Datadog @handles."
  }
}

variable "cloud_siem" {
  description = "Create Cloud SIEM log detection rules on CloudTrail (siem = datadog_cloud_siem)."
  type        = bool
  default     = false
  nullable    = false
}

variable "tags" {
  description = "Additional AWS tags. project, env and managed come from the root provider default_tags."
  type        = map(string)
  default     = {}
}

variable "security_lake" {
  description = "Single-account non-rollup Security Lake read scope for Cloud SIEM."
  type = object({
    bucket_arn   = string
    source_names = set(string)
    region       = string
    kms_key_arn  = string
  })
  default = null
  validation {
    condition = var.security_lake == null ? true : try(
      length(var.aws.datadog_principal_arns) > 0 && alltrue([
        for a in var.aws.datadog_principal_arns :
        can(regex("^arn:aws:iam::[0-9]{12}:(root|role/[A-Za-z0-9+=,.@_/-]{1,512})$", a))
      ]) &&
      var.cloud_siem && contains(var.aws.regions, var.security_lake.region) &&
      length(trimprefix(var.security_lake.bucket_arn, "arn:aws:s3:::")) <= 63 &&
      can(regex("^arn:aws:s3:::aws-security-data-lake-[a-z0-9.-]*[a-z0-9]$", var.security_lake.bucket_arn)) &&
      !can(regex("[.][.]|[.]mrap$|--x-s3$|--table-s3$|-s3alias$|--ol-s3$", var.security_lake.bucket_arn)) &&
      contains(var.security_lake.source_names, "CLOUD_TRAIL_MGMT") && alltrue([
        for n in var.security_lake.source_names : contains(["CLOUD_TRAIL_MGMT", "VPC_FLOW", "ROUTE53", "SH_FINDINGS"], n)
      ]) &&
      can(regex("^arn:aws:kms:${var.security_lake.region}:${var.aws.account_id}:key/[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$", var.security_lake.kms_key_arn)), false
    )
    error_message = "Lake detections require documented Datadog IAM principal ARNs, Cloud SIEM, an exact lake bucket, CloudTrail management events and a scoped regional KMS key."
  }
}
