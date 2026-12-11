# Pre-implementation (local branch asset). Architecture 01 "Budgets / Cost Anomaly
# Detection — account-level / new candidate". Detective cost controls only: a
# budget notifies, it never stops or deletes resources.
#
# Budgets and Cost Explorer are global APIs served from us-east-1; the root passes
# an aws provider configured for us-east-1 with the account guard.

locals {
  names = {
    budget       = "${var.name_prefix}-budget-monthly"
    monitor      = "${var.name_prefix}-anomaly-services"
    subscription = "${var.name_prefix}-anomaly-alerts"
  }
  use_sns = var.notification.sns_topic_arn != null
}

resource "aws_budgets_budget" "monthly" {
  name         = local.names.budget
  account_id   = var.expected_scope.account_id
  budget_type  = "COST"
  limit_amount = format("%.2f", var.monthly_budget.limit_usd)
  limit_unit   = "USD"
  time_unit    = "MONTHLY"

  # Optional cost allocation tag filter, for example project=<project>. The tag must
  # be activated as a cost allocation tag before it filters anything.
  dynamic "cost_filter" {
    for_each = var.monthly_budget.tag_filter == null ? [] : [var.monthly_budget.tag_filter]
    content {
      name   = "TagKeyValue"
      # Budgets TagKeyValue format: user:<key>$<value>
      values = [format("user:%s$%s", cost_filter.value.key, cost_filter.value.value)]
    }
  }

  dynamic "notification" {
    for_each = var.monthly_budget.notifications
    content {
      comparison_operator        = "GREATER_THAN"
      threshold                  = notification.value.threshold_percent
      threshold_type             = "PERCENTAGE"
      notification_type          = notification.value.type
      subscriber_sns_topic_arns  = local.use_sns ? [var.notification.sns_topic_arn] : []
      subscriber_email_addresses = local.use_sns ? [] : sort(tolist(var.notification.email_addresses))
    }
  }

  tags = merge(var.tags, { Name = local.names.budget, service = "budget" })
}

resource "aws_ce_anomaly_monitor" "services" {
  name              = local.names.monitor
  monitor_type      = "DIMENSIONAL"
  monitor_dimension = "SERVICE"
  tags              = merge(var.tags, { Name = local.names.monitor, service = "anomaly" })
}

resource "aws_ce_anomaly_subscription" "alerts" {
  name             = local.names.subscription
  frequency        = local.use_sns ? "IMMEDIATE" : var.anomaly.email_frequency
  monitor_arn_list = [aws_ce_anomaly_monitor.services.arn]

  dynamic "subscriber" {
    for_each = local.use_sns ? [var.notification.sns_topic_arn] : sort(tolist(var.notification.email_addresses))
    content {
      type    = local.use_sns ? "SNS" : "EMAIL"
      address = subscriber.value
    }
  }

  threshold_expression {
    dimension {
      key           = "ANOMALY_TOTAL_IMPACT_ABSOLUTE"
      match_options = ["GREATER_THAN_OR_EQUAL"]
      values        = [format("%.2f", var.anomaly.total_impact_usd)]
    }
  }

  tags = merge(var.tags, { Name = local.names.subscription, service = "anomaly" })
}
