# Offline test with a mock provider only; no Splunk Observability organization or token is used.
mock_provider "signalfx" {}

variables {
  project     = "test"
  environment = "dev"
  service     = { name = "test-sample-api" }
}

run "four_detectors" {
  command = plan
  assert {
    condition     = length(signalfx_detector.this) == 4 && strcontains(signalfx_detector.this["dbt_failed"].program_text, "test-data")
    error_message = "Four detectors; the dbt detector watches the data namespace."
  }
}

run "rejects_inverted_thresholds" {
  command = plan
  variables {
    service = { name = "test-sample-api", error_pct_warn = 10, error_pct_crit = 5 }
  }
  expect_failures = [var.service]
}
