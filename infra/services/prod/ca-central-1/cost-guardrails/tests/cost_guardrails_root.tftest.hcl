# Pre-implementation native test candidate (not run). Mock provider only; synthetic
# account 000000000000 and the example.com documentation domain.
mock_provider "aws" {}

variables {
  project        = "test"
  aws_account_id = "000000000000"
}

run "inert_by_default" {
  command = plan

  assert {
    condition     = length(output.cost_guardrails) == 0
    error_message = "cost_guardrails = null must create nothing."
  }
}

run "configured_email_channel" {
  command = plan
  variables {
    cost_guardrails_account_reference = {
      schema_version = 1, status = "BLOCKED", activation_permitted = false
      scope          = { project = "test", environment = "prod", partition = "aws", account_id = "000000000000", region = "ca-central-1" }
      mode           = "create", account_owner_environment = "prod", inventory_sha256 = format("%064d", 0)
    }
    cost_guardrails = {
      monthly_budget = { limit_usd = 100 }
      anomaly        = { total_impact_usd = 20 }
      notification   = { email_addresses = ["ops@example.com"] }
    }
  }

  # PROD root must reject creating even a valid, mock-only configuration.
  # The child email_channel positive plan keeps the original resource assertions.
  expect_failures = [var.cost_guardrails]
}

run "rejects_invalid_account" {
  command = plan
  variables {
    aws_account_id = "12345"
  }
  expect_failures = [var.aws_account_id]
}

run "existing_account_inventory_no_resources" {
  command = plan
  variables {
    cost_guardrails_account_reference = {
      schema_version       = 1, status = "BLOCKED", activation_permitted = false
      scope                = { project = "test", environment = "prod", partition = "aws", account_id = "000000000000", region = "ca-central-1" }
      mode                 = "existing", account_owner_environment = "prod", inventory_sha256 = format("%064d", 0)
      services_monitor_arn = "arn:aws:ce::000000000000:anomalymonitor/synthetic"
    }
  }
  assert {
    condition = (length(output.cost_guardrails) == 0 && output.cost_guardrails_reference_candidate.mode == "existing" &&
      !output.cost_guardrails_reference_candidate.activation_permitted && output.cost_guardrails_reference_candidate.billing_region == "us-east-1" &&
      toset([for n in output.cost_guardrails_reference_candidate.planned_notification_thresholds : "${n.type}/${n.threshold_percent}"]) ==
    toset(["ACTUAL/80", "ACTUAL/100", "FORECASTED/100"]))
    error_message = "Existing inventory must not create a monitor or drop PROD's three planned thresholds."
  }
}
run "rejects_existing_without_monitor" {
  command = plan
  variables {
    cost_guardrails_account_reference = {
      schema_version = 1, status = "BLOCKED", activation_permitted = false
      scope          = { project = "test", environment = "prod", partition = "aws", account_id = "000000000000", region = "ca-central-1" }
      mode           = "existing", account_owner_environment = "prod", inventory_sha256 = format("%064d", 0)
    }
  }
  expect_failures = [var.cost_guardrails_account_reference]
}
