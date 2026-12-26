# Offline test with a mock provider only; no Grafana instance or token is used.
mock_provider "grafana" {}

variables {
  project            = "test"
  environment        = "prod"
  metrics_datasource = { uid = "amp", type = "grafana-amazonprometheus-datasource" }
}

run "dashboard_and_rules" {
  command = plan
  assert {
    condition     = grafana_folder.this.title == "test-prod" && length(grafana_rule_group.this.rule) == 2
    error_message = "One folder and two rules per environment."
  }
}

run "rejects_unknown_datasource_type" {
  command = plan
  variables {
    metrics_datasource = { uid = "x", type = "mysql" }
  }
  expect_failures = [var.metrics_datasource]
}
