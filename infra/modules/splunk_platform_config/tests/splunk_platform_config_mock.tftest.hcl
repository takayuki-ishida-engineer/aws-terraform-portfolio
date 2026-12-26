# Pre-implementation native test candidate (pass 11, not run). Mock provider only.
mock_provider "splunk" {}

variables {
  project     = "test-app"
  environment = "stg"
}

run "indexes_role_no_detections" {
  command = plan
  assert {
    condition     = splunk_indexes.this["logs"].frozen_time_period_in_secs == 7776000 && splunk_indexes.this["security"].frozen_time_period_in_secs == 31536000
    error_message = "90-day logs and 365-day security retention."
  }
  assert {
    condition     = splunk_indexes.this["logs"].name == "test_app_stg_logs"
    error_message = "Index names use underscores."
  }
  assert {
    condition     = length(splunk_saved_searches.detection) == 0
    error_message = "No detections unless selected."
  }
}

run "detections" {
  command = plan
  variables {
    security_detections = true
  }
  assert {
    condition     = length(splunk_saved_searches.detection) == 3 && splunk_saved_searches.detection["trail_tamper"].alert_suppress == true
    error_message = "Three suppressed CloudTrail detections."
  }
}

run "rejects_security_shorter_than_logs" {
  command = plan
  variables {
    retention_days = { logs = 400, security = 365 }
  }
  expect_failures = [var.retention_days]
}
