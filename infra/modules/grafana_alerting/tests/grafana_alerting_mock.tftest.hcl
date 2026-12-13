# Pre-implementation native test candidate (pass 11, not run). Mock provider only.
mock_provider "grafana" {}

variables {
  project     = "test"
  environment = "prod"
  metrics_source = {
    kind   = "amp"
    url    = "https://aps-workspaces.ca-central-1.amazonaws.com/workspaces/ws-00000000-0000-0000-0000-000000000000"
    region = "ca-central-1"
  }
}

run "amp_source_without_keys" {
  command = plan
  assert {
    condition     = grafana_data_source.metrics.type == "grafana-amazonprometheus-datasource" && jsondecode(grafana_data_source.metrics.json_data_encoded).authType == "default"
    error_message = "AMP is read with the workspace credentials (SigV4), never a key."
  }
  assert {
    condition     = length(grafana_contact_point.sns) == 0 && length(grafana_rule_group.this.rule) == 2
    error_message = "Two rules; no SNS contact point without a topic."
  }
}

run "rejects_public_prometheus_url" {
  command = plan
  variables {
    metrics_source = { kind = "in_cluster", url = "https://prometheus.example.com" }
  }
  expect_failures = [var.metrics_source]
}
