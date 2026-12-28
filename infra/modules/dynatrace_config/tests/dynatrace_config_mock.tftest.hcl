# Offline test with a mock provider only; no Dynatrace environment or token is used.
mock_provider "dynatrace" {}

variables {
  project     = "test"
  environment = "stg"
}

run "zone_and_alerting" {
  command = plan
  assert {
    condition     = dynatrace_management_zone_v2.this.name == "test-stg" && length(dynatrace_management_zone_v2.this.rules[0].rule) == 2
    error_message = "One zone covers the namespaces and the services of this environment."
  }
  assert {
    condition     = length(dynatrace_alerting.this.rules[0].rule) == 4
    error_message = "One alerting rule per severity level."
  }
}

run "rejects_negative_delay" {
  command = plan
  variables {
    alerting = { performance_delay = -1 }
  }
  expect_failures = [var.alerting]
}
