# Offline test with a mock provider only; no Datadog organization or key is used.
mock_provider "datadog" {}

variables {
  project     = "test"
  environment = "stg"
  service     = { name = "test-sample-api" }
}

run "index_and_monitors" {
  command = plan
  assert {
    condition     = datadog_logs_index.this[0].name == "test-stg-main" && datadog_logs_index.this[0].retention_days == 15 && datadog_logs_index.this[0].filter[0].query == "env:stg"
    error_message = "The environment index keeps 15 days and filters on env."
  }
  assert {
    condition     = strcontains(datadog_monitor.dbt_job_failed[0].query, "kube_namespace:test-data")
    error_message = "The dbt monitor watches the data namespace."
  }
  assert {
    condition     = length(datadog_security_monitoring_rule.this) == 0
    error_message = "No detection rule without caller input."
  }
}

run "logs_only_without_service" {
  command = plan
  variables {
    apm_enabled = false
    service     = null
  }
  assert {
    condition     = length(datadog_monitor.error_ratio) == 0 && length(datadog_logs_index.this) == 1
    error_message = "The logs index does not depend on APM."
  }
}

run "rejects_low_severity_rule" {
  command = plan
  variables {
    security_rules = {
      root_usage = { name = "n", query = "q", message = "m", status = "low", group_by_fields = ["@userIdentity.arn"], tags = [] }
    }
  }
  expect_failures = [var.security_rules]
}
