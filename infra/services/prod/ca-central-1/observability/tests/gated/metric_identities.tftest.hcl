# gate monitoring.tf var.monitoring_design == null
# gate preimpl-observability.tf var.amp_ingest_identity == null
# gate preimpl-observability.tf var.amp_query_identity == null
# Offline plan behind the gates: the collector writes into the workspace of this root and the dashboards read it. The repository keeps every gate closed. All identifiers are dummies.
mock_provider "aws" {}

override_resource {
  target          = module.metrics_workspace["this"].aws_prometheus_workspace.this
  override_during = plan
  values          = { arn = "arn:aws:aps:ca-central-1:111111111111:workspace/ws-00000000-0000-0000-0000-000000000001", prometheus_endpoint = "https://aps-workspaces.ca-central-1.amazonaws.com/workspaces/ws-00000000-0000-0000-0000-000000000001/" }
}

variables {
  scope                          = { project = "project", environment = "prod", partition = "aws", account_id = "111111111111", region = "ca-central-1" }
  w1_consumer_scope              = { project = "project", account_id = "111111111111" }
  technology_selection_reference = { cloud_provider = "aws", scope = { project = "project", environment = "prod", partition = "aws", account_id = "111111111111", region = "ca-central-1" }, selection = { interface_version = 1, environment = "prod", or = { apm = "datadog", log_analytics = "unselected", gitops = "eks_argocd_capability", artifact_registry = "amazon_ecr", event_streaming = "amazon_msk", metrics_storage = "amazon_managed_prometheus", visualization = "self_managed_grafana", secrets_management = "aws_secrets_manager", relational_database = "aurora_postgresql", ai_search = "unselected", siem = "unselected" }, and = { opentelemetry_adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false }, optional = { vault_dynamic_credentials = false, solarwinds_observability = false, bmc_helix = false }, sha256 = "b8ca0286b2a1ddd7ab7387c66a257c412729b6c12c631f07143a094edfedb76a" } }
  selection_receipt_candidate    = { edge = "E100", producer_commit = "0000000000000000000000000000000000000000", producer_tree = "0000000000000000000000000000000000000000", selection_sha256 = "b8ca0286b2a1ddd7ab7387c66a257c412729b6c12c631f07143a094edfedb76a", payload_sha256 = "0b42084af1f5f68666fde42dba530a54402df113ec21624bfd20c3a7d74902e3", expires_at = "2099-12-31T23:59:59Z" }
  monitoring_design = {
    keys                 = { data = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000002", logs = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000001", operations = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000003" }
    service_boundary_arn = "arn:aws:iam::111111111111:policy/project-prod-policy-boundary-service"
    pod_boundary_arn     = "arn:aws:iam::111111111111:policy/project-prod-policy-boundary-workload"
    metrics              = {}
  }
  amp_ingest_identity = { service_accounts = { prometheus = { namespace = "monitoring", name = "project-prometheus" } }, selection_reference = { interface_version = 1, environment = "prod", or = { apm = "datadog", log_analytics = "unselected", gitops = "eks_argocd_capability", artifact_registry = "amazon_ecr", event_streaming = "amazon_msk", metrics_storage = "amazon_managed_prometheus", visualization = "self_managed_grafana", secrets_management = "aws_secrets_manager", relational_database = "aurora_postgresql", ai_search = "unselected", siem = "unselected" }, and = { opentelemetry_adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false }, optional = { vault_dynamic_credentials = false, solarwinds_observability = false, bmc_helix = false }, sha256 = "b8ca0286b2a1ddd7ab7387c66a257c412729b6c12c631f07143a094edfedb76a" } }
  amp_query_identity  = { selection_reference = { interface_version = 1, environment = "prod", or = { apm = "datadog", log_analytics = "unselected", gitops = "eks_argocd_capability", artifact_registry = "amazon_ecr", event_streaming = "amazon_msk", metrics_storage = "amazon_managed_prometheus", visualization = "self_managed_grafana", secrets_management = "aws_secrets_manager", relational_database = "aurora_postgresql", ai_search = "unselected", siem = "unselected" }, and = { opentelemetry_adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false }, optional = { vault_dynamic_credentials = false, solarwinds_observability = false, bmc_helix = false }, sha256 = "b8ca0286b2a1ddd7ab7387c66a257c412729b6c12c631f07143a094edfedb76a" } }
}

run "writer_and_reader_use_the_same_workspace" {
  command = plan
  assert {
    condition     = output.observability_units_candidate.amp_ingest_identity["candidate"].workspace_arn == "arn:aws:aps:ca-central-1:111111111111:workspace/ws-00000000-0000-0000-0000-000000000001" && output.observability_units_candidate.amp_query_identity["candidate"].workspace_arn == "arn:aws:aps:ca-central-1:111111111111:workspace/ws-00000000-0000-0000-0000-000000000001"
    error_message = "Both roles are limited to the workspace that this root creates."
  }
  assert {
    condition     = output.effective_selection_candidate.input_status.metrics == "BOUND_OFFLINE" && output.effective_selection_candidate.input_status.amp_ingest_identity == "BOUND_OFFLINE" && output.monitoring_candidate.metrics.workspace_arn == "arn:aws:aps:ca-central-1:111111111111:workspace/ws-00000000-0000-0000-0000-000000000001"
    error_message = "The selection is fulfilled by the PROD path."
  }
}

run "another_writer_is_refused" {
  command = plan
  variables {
    amp_ingest_identity = { service_accounts = { other = { namespace = "monitoring", name = "project-other" } }, selection_reference = { interface_version = 1, environment = "prod", or = { apm = "datadog", log_analytics = "unselected", gitops = "eks_argocd_capability", artifact_registry = "amazon_ecr", event_streaming = "amazon_msk", metrics_storage = "amazon_managed_prometheus", visualization = "self_managed_grafana", secrets_management = "aws_secrets_manager", relational_database = "aurora_postgresql", ai_search = "unselected", siem = "unselected" }, and = { opentelemetry_adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false }, optional = { vault_dynamic_credentials = false, solarwinds_observability = false, bmc_helix = false }, sha256 = "b8ca0286b2a1ddd7ab7387c66a257c412729b6c12c631f07143a094edfedb76a" } }
  }
  expect_failures = [var.amp_ingest_identity]
}
