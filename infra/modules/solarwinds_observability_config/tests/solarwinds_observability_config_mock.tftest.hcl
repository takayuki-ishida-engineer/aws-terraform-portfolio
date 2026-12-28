# Pre-implementation native test candidate (pass 11, not run). Mock provider only.
mock_provider "swo" {}

variables {
  project     = "test"
  environment = "stg"
}

run "no_alerts_by_default" {
  command = plan
  assert {
    condition     = length(swo_alert.this) == 0
    error_message = "No alert without hybrid or network scope."
  }
}

run "rejects_bad_threshold" {
  command = plan
  variables {
    alerts = {
      cpu = { severity = "CRITICAL", metric_name = "x", target_entity_types = ["Host"], aggregation_type = "AVG", threshold = "90%", duration = "5m" }
    }
  }
  expect_failures = [var.alerts]
}
