# Offline test with a mock provider only; no Sumo Logic organization or access key is used.
mock_provider "sumologic" {}

variables {
  project           = "test"
  environment       = "prod"
  security_category = "test/prod/security"
  log_monitors = {
    root_usage = { name = "root", query = "_sourceCategory=test/prod/security | where true" }
  }
}

run "partition_and_monitor" {
  command = plan
  assert {
    condition     = sumologic_partition.security.retention_period == 365 && sumologic_partition.security.name == "test_prod_security"
    error_message = "The security partition keeps one year."
  }
  assert {
    condition     = length(sumologic_monitor.this) == 1
    error_message = "One monitor per caller entry."
  }
}

run "rejects_foreign_category" {
  command = plan
  variables {
    security_category = "test/dev/security"
    log_monitors      = {}
  }
  expect_failures = [var.security_category]
}
