# Pre-implementation native test candidate (not run). Mock provider only; synthetic
# account 000000000000. Budgets and Cost Explorer are detective controls: these runs
# check names, thresholds and the single notification channel, nothing else.
mock_provider "aws" {}

variables {
  expected_scope = { environment = "dev", partition = "aws", region = "us-east-1", account_id = "000000000000" }
  name_prefix    = "test-dev"
  monthly_budget = { limit_usd = 50, tag_filter = { key = "project", value = "test" } }
  anomaly        = { total_impact_usd = 10 }
  notification   = { sns_topic_arn = "arn:aws:sns:us-east-1:000000000000:test-dev-sns-cost" }
}

run "sns_channel" {
  command = plan

  assert {
    condition     = aws_budgets_budget.monthly.name == "test-dev-budget-monthly" && aws_budgets_budget.monthly.limit_amount == "50.00" && aws_budgets_budget.monthly.time_unit == "MONTHLY"
    error_message = "Budget name, amount and period must follow the module contract."
  }
  assert {
    condition     = tolist(one(aws_budgets_budget.monthly.cost_filter).values) == tolist(["user:project$test"])
    error_message = "The tag filter must use the Budgets TagKeyValue format."
  }
  assert {
    condition     = length(aws_budgets_budget.monthly.notification) == 2 && alltrue([for n in aws_budgets_budget.monthly.notification : n.subscriber_sns_topic_arns == toset(["arn:aws:sns:us-east-1:000000000000:test-dev-sns-cost"]) && length(n.subscriber_email_addresses) == 0])
    error_message = "Default ACTUAL 80% and FORECASTED 100% notifications must go only to the SNS topic."
  }
  assert {
    condition     = aws_ce_anomaly_subscription.alerts.frequency == "IMMEDIATE" && one(aws_ce_anomaly_subscription.alerts.subscriber).type == "SNS"
    error_message = "SNS anomaly subscriptions must be IMMEDIATE."
  }
  assert {
    condition     = aws_ce_anomaly_monitor.services.monitor_type == "DIMENSIONAL" && aws_ce_anomaly_monitor.services.monitor_dimension == "SERVICE"
    error_message = "The anomaly monitor watches AWS services."
  }
  assert {
    condition     = length(output.required_topic_policy_statements) == 2 && output.required_topic_policy_statements[0].Condition.StringEquals["aws:SourceAccount"] == "000000000000"
    error_message = "Topic policy statements must be confined to the expected account."
  }
}

run "email_channel" {
  command = plan
  variables {
    monthly_budget = { limit_usd = 50 }
    anomaly        = { total_impact_usd = 10, email_frequency = "WEEKLY" }
    notification   = { email_addresses = ["ops@example.com"] }
  }

  assert {
    condition     = length(aws_budgets_budget.monthly.cost_filter) == 0 && alltrue([for n in aws_budgets_budget.monthly.notification : length(n.subscriber_sns_topic_arns) == 0])
    error_message = "Without tag_filter or SNS, the budget has no filter and only email subscribers."
  }
  assert {
    condition     = aws_ce_anomaly_subscription.alerts.frequency == "WEEKLY" && one(aws_ce_anomaly_subscription.alerts.subscriber).type == "EMAIL"
    error_message = "Email anomaly subscriptions use the requested frequency."
  }
  assert {
    condition     = length(output.required_topic_policy_statements) == 0
    error_message = "No topic policy is needed for email delivery."
  }
}

run "rejects_both_channels" {
  command = plan
  variables {
    notification = { sns_topic_arn = "arn:aws:sns:us-east-1:000000000000:test-dev-sns-cost", email_addresses = ["ops@example.com"] }
  }
  expect_failures = [var.notification]
}

run "rejects_cross_account_topic" {
  command = plan
  variables {
    notification = { sns_topic_arn = "arn:aws:sns:us-east-1:111111111111:test-dev-sns-cost" }
  }
  expect_failures = [var.notification]
}

run "rejects_unknown_notification_type" {
  command = plan
  variables {
    monthly_budget = { limit_usd = 50, notifications = [{ type = "STOP", threshold_percent = 100 }] }
  }
  expect_failures = [var.monthly_budget]
}

run "rejects_non_positive_limit" {
  command = plan
  variables {
    monthly_budget = { limit_usd = 0 }
  }
  expect_failures = [var.monthly_budget]
}

run "prod_email_thresholds" {
  command = plan
  variables {
    expected_scope = { environment = "prod", partition = "aws", region = "ca-central-1", account_id = "000000000000" }
    name_prefix    = "test-prod"
    monthly_budget = { limit_usd = 100, notifications = [
      { type = "ACTUAL", threshold_percent = 80 },
      { type = "ACTUAL", threshold_percent = 100 },
      { type = "FORECASTED", threshold_percent = 100 }
    ] }
    notification = { email_addresses = ["ops@example.com"] }
  }
  assert {
    condition = (output.budget_name == "test-prod-budget-monthly" && length(output.required_topic_policy_statements) == 0 &&
      length(aws_budgets_budget.monthly.notification) == 3 &&
    alltrue([for n in aws_budgets_budget.monthly.notification : toset(n.subscriber_email_addresses) == toset(["ops@example.com"]) && length(n.subscriber_sns_topic_arns) == 0]))
    error_message = "Synthetic PROD module plans must preserve all 3 thresholds, budget naming and email-only delivery."
  }
}
