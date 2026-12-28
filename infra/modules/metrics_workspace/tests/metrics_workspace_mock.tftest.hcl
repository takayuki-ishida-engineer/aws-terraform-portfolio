# Offline plan of the metrics store with synthetic values and a mock provider.
mock_provider "aws" {}

variables {
  scope     = { project = "project", environment = "prod", partition = "aws", account_id = "000000000000", region = "ca-central-1" }
  workspace = { data_key_arn = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000002", logs_key_arn = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000001" }
}

run "encrypted_store_without_a_trace_role" {
  command = plan
  assert {
    condition     = aws_prometheus_workspace.this["this"].kms_key_arn == var.workspace.data_key_arn && aws_prometheus_workspace_configuration.this["this"].retention_period_in_days == 150 && length(aws_iam_role.traces) == 0
    error_message = "The Datadog profile has no X-Ray role."
  }
}

run "native_profile_sends_traces" {
  command = plan
  variables {
    trace_collector = { cluster_name = "project-prod-eks", namespace = "project-observability", service_account = "project-adot", permissions_boundary_arn = "arn:aws:iam::000000000000:policy/project-prod-policy-boundary-workload" }
  }
  assert {
    condition     = jsondecode(aws_iam_role.traces["this"].assume_role_policy).Statement[0].Condition.StringEquals["aws:RequestTag/kubernetes-service-account"] == "project-adot" && output.metrics.trace_collector_role == "arn:aws:iam::000000000000:role/project-prod-role-adot-collector"
    error_message = "Only the collector of this cluster can send."
  }
}

run "shared_key_is_refused" {
  command = plan
  variables {
    workspace = { data_key_arn = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000002", logs_key_arn = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000002" }
  }
  expect_failures = [var.workspace]
}
