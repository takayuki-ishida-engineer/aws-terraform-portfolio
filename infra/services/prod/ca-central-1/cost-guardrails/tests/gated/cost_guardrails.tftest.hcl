# gate main.tf var.cost_guardrails == null
# Offline plan behind the gate: one budget and one monitor of the account with the reviewed topic. The repository keeps every gate closed. All identifiers are dummies.
mock_provider "aws" {}

variables {
  project        = "project"
  aws_account_id = "111111111111"
  cost_guardrails_account_reference = {
    schema_version = 1, status = "BLOCKED", activation_permitted = false, scope = { project = "project", environment = "prod", partition = "aws", account_id = "111111111111", region = "ca-central-1" }
    mode           = "create", account_owner_environment = "prod", inventory_sha256 = "0000000000000000000000000000000000000000000000000000000000000000"
  }
  cost_notification_reference = {
    schema_version = 1, status = "BLOCKED", activation_permitted = false, scope = { project = "project", environment = "prod", partition = "aws", account_id = "111111111111", region = "ca-central-1" }
    topic_arn      = "arn:aws:sns:us-east-1:111111111111:project-prod-sns-cost", policy_evidence_sha256 = "0000000000000000000000000000000000000000000000000000000000000000"
  }
  cost_guardrails = {
    monthly_budget = { limit_usd = 100, tag_filter = { key = "project", value = "project" } }
    anomaly        = { total_impact_usd = 20 }
    notification   = { sns_topic_arn = "arn:aws:sns:us-east-1:111111111111:project-prod-sns-cost" }
  }
}

run "budget_and_monitor_use_the_reviewed_topic" {
  command = plan
  assert {
    condition     = length(output.cost_guardrails["account"].required_topic_policy_statements) == 2 && output.cost_guardrails["account"].notification_key_policy_requirements.topic_arn == "arn:aws:sns:us-east-1:111111111111:project-prod-sns-cost"
    error_message = "Budgets and the cost monitor publish to the reviewed topic only."
  }
}

run "an_existing_monitor_is_not_made_again" {
  command = plan
  variables {
    cost_guardrails_account_reference = {
      schema_version = 1, status = "BLOCKED", activation_permitted = false, scope = { project = "project", environment = "prod", partition = "aws", account_id = "111111111111", region = "ca-central-1" }
      mode           = "existing", account_owner_environment = "prod", inventory_sha256 = "0000000000000000000000000000000000000000000000000000000000000000", services_monitor_arn = "arn:aws:ce::111111111111:anomalymonitor/00000000-0000-0000-0000-000000000001"
    }
  }
  expect_failures = [var.cost_guardrails]
}
