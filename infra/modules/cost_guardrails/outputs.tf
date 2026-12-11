output "budget_name" {
  value = aws_budgets_budget.monthly.name
}

output "anomaly_monitor_arn" {
  value = aws_ce_anomaly_monitor.services.arn
}

output "anomaly_subscription_arn" {
  value = aws_ce_anomaly_subscription.alerts.arn
}

output "required_topic_policy_statements" {
  description = "Statements the SNS topic owner must add when notification.sns_topic_arn is used. This module does not change the topic policy."
  value = var.notification.sns_topic_arn == null ? [] : [
    { Sid = "AllowBudgetsPublish", Effect = "Allow", Principal = { Service = "budgets.amazonaws.com" }, Action = "SNS:Publish", Resource = var.notification.sns_topic_arn, Condition = { StringEquals = { "aws:SourceAccount" = var.expected_scope.account_id } } },
    { Sid = "AllowCostAnomalyPublish", Effect = "Allow", Principal = { Service = "costalerts.amazonaws.com" }, Action = "SNS:Publish", Resource = var.notification.sns_topic_arn, Condition = { StringEquals = { "aws:SourceAccount" = var.expected_scope.account_id } } },
  ]
}
