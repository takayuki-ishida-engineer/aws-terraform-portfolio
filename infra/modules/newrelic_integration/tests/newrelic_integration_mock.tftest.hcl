# Pre-implementation native test candidate (pass 11, not run). Mock providers only.
mock_provider "aws" {
  mock_data "aws_iam_policy_document" {
    defaults = { json = "{\"Version\":\"2012-10-17\",\"Statement\":[]}" }
  }
}

mock_provider "newrelic" {}

variables {
  project             = "test"
  environment         = "prod"
  newrelic_account_id = "1234567"
  aws_regions         = ["ca-central-1"]
  service             = { app_name = "test-sample-api" }
}

run "pull_mode_and_conditions" {
  command = plan
  assert {
    condition     = newrelic_cloud_aws_link_account.this.metric_collection_mode == "PULL" && newrelic_cloud_aws_link_account.this.name == "test-prod"
    error_message = "API polling only; no license key leaves New Relic."
  }
  assert {
    condition     = sort(keys(newrelic_nrql_alert_condition.this)) == ["dbt_failed", "error_pct", "p95_latency", "restarts"]
    error_message = "Four conditions per environment."
  }
  assert {
    condition     = strcontains(newrelic_nrql_alert_condition.this["dbt_failed"].nrql[0].query, "namespaceName = 'test-data'")
    error_message = "The dbt condition watches the data namespace."
  }
}

run "rejects_fast_polling_value" {
  command = plan
  variables {
    polling_interval_seconds = 10
  }
  expect_failures = [var.polling_interval_seconds]
}
