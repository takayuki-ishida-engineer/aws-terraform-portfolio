variable "expected_scope" {
  description = "Explicit account scope; the root restricts the provider account."
  type        = object({ environment = string, partition = string, region = string, account_id = string })
  nullable    = false
  validation {
    condition     = contains(["dev", "stg", "prod"], var.expected_scope.environment) && var.expected_scope.partition == "aws" && can(regex("^[0-9]{12}$", var.expected_scope.account_id))
    error_message = "Expected scope must identify dev/stg/prod, aws and an explicit 12-digit account."
  }
}

variable "name_prefix" {
  description = "Required <project>-<env> naming prefix."
  type        = string
  nullable    = false
  validation {
    condition     = can(regex("^[a-z][a-z0-9-]{0,18}[a-z0-9]$", var.name_prefix))
    error_message = "name_prefix must be 2-20 lowercase letters, digits or hyphens."
  }
}

variable "monthly_budget" {
  description = "Monthly cost budget in USD with percentage notifications (ACTUAL or FORECASTED). The amount is an alert threshold, not a hard limit."
  type = object({
    limit_usd     = number
    tag_filter    = optional(object({ key = string, value = string }))
    notifications = optional(list(object({ type = string, threshold_percent = number })), [{ type = "ACTUAL", threshold_percent = 80 }, { type = "FORECASTED", threshold_percent = 100 }])
  })
  nullable = false
  validation {
    condition = var.monthly_budget.limit_usd > 0 && var.monthly_budget.limit_usd <= 1000000 && length(var.monthly_budget.notifications) > 0 && length(var.monthly_budget.notifications) <= 5 && alltrue([for n in var.monthly_budget.notifications :
    contains(["ACTUAL", "FORECASTED"], n.type) && n.threshold_percent > 0 && n.threshold_percent <= 1000])
    error_message = "limit_usd must be positive; 1-5 notifications of type ACTUAL or FORECASTED with a 0-1000 percent threshold."
  }
  validation {
    condition     = var.monthly_budget.tag_filter == null || try(can(regex("^[A-Za-z0-9_.:/=+@-]{1,128}$", var.monthly_budget.tag_filter.key)) && can(regex("^[A-Za-z0-9_.:/=+@ -]{1,256}$", var.monthly_budget.tag_filter.value)), false)
    error_message = "tag_filter needs a valid cost allocation tag key and value."
  }
}

variable "anomaly" {
  description = "Cost anomaly alert: total impact threshold in USD; email_frequency applies only when email subscribers are used (SNS uses IMMEDIATE)."
  type = object({
    total_impact_usd = number
    email_frequency  = optional(string, "DAILY")
  })
  nullable = false
  validation {
    condition     = var.anomaly.total_impact_usd > 0 && contains(["DAILY", "WEEKLY"], var.anomaly.email_frequency)
    error_message = "total_impact_usd must be positive; email_frequency must be DAILY or WEEKLY."
  }
}

variable "notification" {
  description = "Exactly one channel: an existing SNS topic ARN (its policy must allow budgets.amazonaws.com and costalerts.amazonaws.com to publish), or 1-10 email addresses kept in untracked local.auto.tfvars."
  type = object({
    sns_topic_arn   = optional(string)
    email_addresses = optional(set(string), [])
  })
  nullable = false
  validation {
    condition = (var.notification.sns_topic_arn != null) != (length(var.notification.email_addresses) > 0) && (
      var.notification.sns_topic_arn == null ? true : can(regex("^arn:aws:sns:[a-z0-9-]+:${var.expected_scope.account_id}:[A-Za-z0-9_-]{1,256}$", var.notification.sns_topic_arn))
      ) && length(var.notification.email_addresses) <= 10 && alltrue([for e in var.notification.email_addresses : can(regex("^[^@\\s]+@[^@\\s]+\\.[^@\\s]+$", e))])
    error_message = "Set either a same-account SNS topic ARN or 1-10 email addresses, not both."
  }
}

variable "tags" {
  description = "Additional non-secret tags. Module-owned Name and service tags take precedence."
  type        = map(string)
  default     = {}
  nullable    = false
}
