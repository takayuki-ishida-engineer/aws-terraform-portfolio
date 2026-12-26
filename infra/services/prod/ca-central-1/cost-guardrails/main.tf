# PROD inventory-only proposal. No billing resources or notifications are authorized.
# cost_guardrails = null (committed default) creates nothing. Budgets and Cost
# Explorer are global APIs served from us-east-1, so the provider uses us-east-1
# while the root keeps the ca-central-1 path of the environment.

variable "project" {
  type     = string
  nullable = false
  validation {
    condition     = can(regex("^[a-z][a-z0-9-]{0,14}[a-z0-9]$", var.project))
    error_message = "project must be lowercase letters, digits or hyphens."
  }
}

variable "aws_account_id" {
  type     = string
  nullable = false
  validation {
    condition     = can(regex("^[0-9]{12}$", var.aws_account_id))
    error_message = "aws_account_id must be 12 digits."
  }
}

variable "cost_guardrails" {
  description = "M2a requires null. Future recipients require separate approval and must remain untracked."
  type = object({
    monthly_budget = object({
      limit_usd     = number
      tag_filter    = optional(object({ key = string, value = string }))
      notifications = optional(list(object({ type = string, threshold_percent = number })))
    })
    anomaly = object({
      total_impact_usd = number
      email_frequency  = optional(string)
    })
    notification = object({
      sns_topic_arn   = optional(string)
      email_addresses = optional(set(string))
    })
  })
  default = null

  validation {
    condition     = var.cost_guardrails == null
    error_message = "M2a blocks cost guardrail creation."
  }

  validation {
    condition = var.cost_guardrails == null ? true : try(
      var.cost_guardrails_account_reference.mode == "create" &&
      var.cost_guardrails.monthly_budget.limit_usd > 0 && var.cost_guardrails.anomaly.total_impact_usd > 0 &&
      (var.cost_guardrails.monthly_budget.tag_filter == null ? true :
      { project = var.project, env = local.environment }[var.cost_guardrails.monthly_budget.tag_filter.key] == var.cost_guardrails.monthly_budget.tag_filter.value) &&
      (var.cost_guardrails.monthly_budget.notifications == null ? true : (
        toset([for n in var.cost_guardrails.monthly_budget.notifications : jsonencode([n.type, n.threshold_percent])]) == toset([for n in local.prod_budget_alerts : jsonencode([n.type, n.threshold_percent])]) &&
        length(distinct([for n in var.cost_guardrails.monthly_budget.notifications : jsonencode([n.type, n.threshold_percent])])) == length(var.cost_guardrails.monthly_budget.notifications) &&
        alltrue([for n in var.cost_guardrails.monthly_budget.notifications :
        contains(["ACTUAL", "FORECASTED"], n.type) && n.threshold_percent > 0])
      )) &&
      (var.cost_guardrails.notification.sns_topic_arn == null ? (
        length(var.cost_guardrails.notification.email_addresses) > 0 &&
        alltrue([for email in var.cost_guardrails.notification.email_addresses : can(regex("^[^@[:space:]]+@[^@[:space:]]+$", email))])
        ) : var.cost_guardrails.notification.email_addresses == null &&
      var.cost_guardrails.notification.sns_topic_arn == var.cost_notification_reference.topic_arn), false
    )
    error_message = "Require reviewed create mode, positive limits, matching tag, distinct thresholds and exactly one notification channel."
  }
}

locals {
  environment = "prod"
  name_prefix = "${var.project}-${local.environment}"
  # Explicit PROD design; preserve child defaults and the existing DEV tests.
  prod_budget_alerts = [
    { type = "ACTUAL", threshold_percent = 80 },
    { type = "ACTUAL", threshold_percent = 100 },
    { type = "FORECASTED", threshold_percent = 100 },
  ]
  monthly_budget = var.cost_guardrails == null ? null : {
    limit_usd     = var.cost_guardrails.monthly_budget.limit_usd
    tag_filter    = var.cost_guardrails.monthly_budget.tag_filter
    notifications = var.cost_guardrails.monthly_budget.notifications == null ? local.prod_budget_alerts : var.cost_guardrails.monthly_budget.notifications
  }
  anomaly      = try(var.cost_guardrails.anomaly, null)
  notification = try(var.cost_guardrails.notification, null)
}

provider "aws" {
  region              = "us-east-1"
  allowed_account_ids = [var.aws_account_id]
  default_tags {
    tags = {
      project = var.project
      env     = local.environment
      managed = "terraform"
    }
  }
}

module "cost_guardrails" {
  source   = "../../../../modules/cost_guardrails"
  for_each = var.cost_guardrails == null ? {} : { account = true }

  expected_scope = { environment = local.environment, partition = "aws", region = "ca-central-1", account_id = var.aws_account_id }
  name_prefix    = local.name_prefix
  monthly_budget = local.monthly_budget
  anomaly        = local.anomaly
  notification   = local.notification
}

output "cost_guardrails" {
  value = { for k, m in module.cost_guardrails : k => { budget_name = m.budget_name, anomaly_monitor_arn = m.anomaly_monitor_arn, required_topic_policy_statements = m.required_topic_policy_statements, anomaly_subscription_arn = m.anomaly_subscription_arn, notification_key_policy_requirements = m.notification_key_policy_requirements } }
}

locals {
  cost_scope = { project = var.project, environment = local.environment, partition = "aws", account_id = var.aws_account_id, region = "ca-central-1" }
}

variable "cost_guardrails_account_reference" {
  type = object({
    schema_version            = number
    status                    = string
    activation_permitted      = bool
    scope                     = object({ project = string, environment = string, partition = string, account_id = string, region = string })
    mode                      = string
    account_owner_environment = string
    services_monitor_arn      = optional(string)
    inventory_sha256          = string
  })
  default = null
  validation {
    condition = var.cost_guardrails_account_reference == null ? true : try(
      var.cost_guardrails_account_reference.schema_version == 1 &&
      var.cost_guardrails_account_reference.status == "BLOCKED" &&
      var.cost_guardrails_account_reference.activation_permitted == false &&
      var.cost_guardrails_account_reference.scope == local.cost_scope &&
      var.cost_guardrails_account_reference.account_owner_environment == local.environment &&
      contains(["create", "existing", "disabled"], var.cost_guardrails_account_reference.mode) &&
      can(regex("^[a-f0-9]{64}$", var.cost_guardrails_account_reference.inventory_sha256)) &&
      (var.cost_guardrails_account_reference.mode == "existing" ?
        can(regex("^arn:aws:ce::${var.aws_account_id}:anomalymonitor/[A-Za-z0-9_-]+$", var.cost_guardrails_account_reference.services_monitor_arn)) :
      var.cost_guardrails_account_reference.services_monitor_arn == null), false
    )
    error_message = "Require scoped PROD billing ownership and independent inventory metadata. Only existing mode accepts a monitor ARN."
  }
}

variable "cost_notification_reference" {
  type = object({
    schema_version         = number
    status                 = string
    activation_permitted   = bool
    scope                  = object({ project = string, environment = string, partition = string, account_id = string, region = string })
    topic_arn              = string
    key_arn                = optional(string)
    policy_evidence_sha256 = string
  })
  default = null
  validation {
    condition = var.cost_notification_reference == null ? true : try(
      var.cost_notification_reference.schema_version == 1 && var.cost_notification_reference.status == "BLOCKED" &&
      var.cost_notification_reference.activation_permitted == false && var.cost_notification_reference.scope == local.cost_scope &&
      can(regex("^[a-f0-9]{64}$", var.cost_notification_reference.policy_evidence_sha256)) &&
      can(regex("^arn:aws:sns:[a-z]{2}(-[a-z]+)+-[0-9]:${var.aws_account_id}:[A-Za-z0-9_-]{1,256}$", var.cost_notification_reference.topic_arn)) &&
      (var.cost_notification_reference.key_arn == null ? true :
      can(regex("^arn:aws:kms:${split(":", var.cost_notification_reference.topic_arn)[3]}:${var.aws_account_id}:key/[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$", var.cost_notification_reference.key_arn))), false
    )
    error_message = "Require an owned topic with explicit Region, matching optional CMK and independent policy evidence."
  }
}

output "cost_guardrails_reference_candidate" {
  value = {
    schema_version                  = 1
    status                          = "BLOCKED"
    activation_permitted            = false
    scope                           = local.cost_scope
    account_owner_environment       = try(var.cost_guardrails_account_reference.account_owner_environment, null)
    mode                            = try(var.cost_guardrails_account_reference.mode, "disabled")
    billing_region                  = "us-east-1"
    planned_notification_thresholds = local.prod_budget_alerts
    external_monitor_arn            = try(var.cost_guardrails_account_reference.mode == "existing" ? var.cost_guardrails_account_reference.services_monitor_arn : null, null)
    topic_arn                       = try(var.cost_guardrails_account_reference.mode == "existing" ? var.cost_notification_reference.topic_arn : var.cost_guardrails.notification.sns_topic_arn, null)
    resources = { for k, m in module.cost_guardrails : k => {
      budget_name              = m.budget_name
      anomaly_monitor_arn      = m.anomaly_monitor_arn
      anomaly_subscription_arn = m.anomaly_subscription_arn
    } }
    blockers = ["ACCOUNT_OWNERSHIP_PENDING", "INVENTORY_ABSENCE_UNVERIFIED", "COST_APPROVAL_PENDING", "TAG_ACTIVATION_PENDING", "NOTIFICATION_EVIDENCE_PENDING"]
  }
}
