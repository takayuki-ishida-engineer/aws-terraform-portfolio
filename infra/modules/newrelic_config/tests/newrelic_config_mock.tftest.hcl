# Offline test with a mock provider only; no New Relic account or key is used.
mock_provider "newrelic" {}

variables {
  project     = "test"
  environment = "prod"
  service     = { app_name = "test-sample-api" }
}

run "policy_and_conditions" {
  command = plan
  assert {
    condition     = newrelic_alert_policy.this.name == "test-prod" && length(newrelic_nrql_alert_condition.this) == 4
    error_message = "One policy with four conditions per environment."
  }
  assert {
    condition     = strcontains(newrelic_nrql_alert_condition.this["dbt_failed"].nrql[0].query, "namespaceName = 'test-data'")
    error_message = "The dbt condition watches the data namespace."
  }
}

run "rejects_inverted_thresholds" {
  command = plan
  variables {
    service = { app_name = "test-sample-api", error_pct_warn = 10, error_pct_crit = 5 }
  }
  expect_failures = [var.service]
}
