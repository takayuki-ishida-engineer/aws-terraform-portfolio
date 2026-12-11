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
    cost_guardrails = {
      monthly_budget = { limit_usd = 100 }
      anomaly        = { total_impact_usd = 20 }
      notification   = { email_addresses = ["ops@example.com"] }
    }
  }

  assert {
    condition     = output.cost_guardrails.account.budget_name == "test-dev-budget-monthly" && length(output.cost_guardrails.account.required_topic_policy_statements) == 0
    error_message = "The root passes <project>-dev and drops unset optional attributes so module defaults apply."
  }
}

run "rejects_invalid_account" {
  command = plan
  variables {
    aws_account_id = "12345"
  }
  expect_failures = [var.aws_account_id]
}
