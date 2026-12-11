# Pre-implementation DEV root for account-level cost guardrails (local branch asset).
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
  description = "null creates nothing. Set the object only in untracked local.auto.tfvars after approval; email addresses are local values."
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
}

locals {
  environment = "dev"
  name_prefix = "${var.project}-${local.environment}"
  # Drop null optional attributes so the module defaults apply.
  monthly_budget = var.cost_guardrails == null ? null : { for k, v in var.cost_guardrails.monthly_budget : k => v if v != null }
  anomaly        = var.cost_guardrails == null ? null : { for k, v in var.cost_guardrails.anomaly : k => v if v != null }
  notification   = var.cost_guardrails == null ? null : { for k, v in var.cost_guardrails.notification : k => v if v != null }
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
  value = { for k, m in module.cost_guardrails : k => { budget_name = m.budget_name, anomaly_monitor_arn = m.anomaly_monitor_arn, required_topic_policy_statements = m.required_topic_policy_statements } }
}
