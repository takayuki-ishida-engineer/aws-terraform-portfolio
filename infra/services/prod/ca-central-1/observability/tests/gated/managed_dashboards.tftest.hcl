# gate monitoring.tf var.monitoring_design == null
# gate preimpl-observability.tf var.managed_grafana == null
# Offline plan behind the gates: the managed dashboards read the workspace of this root over private endpoints. The repository keeps every gate closed. All identifiers are dummies.
mock_provider "aws" {}

override_resource {
  target          = module.metrics_workspace["this"].aws_prometheus_workspace.this
  override_during = plan
  values          = { arn = "arn:aws:aps:ca-central-1:111111111111:workspace/ws-00000000-0000-0000-0000-000000000001", prometheus_endpoint = "https://aps-workspaces.ca-central-1.amazonaws.com/workspaces/ws-00000000-0000-0000-0000-000000000001/" }
}

variables {
  scope                          = { project = "project", environment = "prod", partition = "aws", account_id = "111111111111", region = "ca-central-1" }
  w1_consumer_scope              = { project = "project", account_id = "111111111111" }
  technology_selection_reference = { cloud_provider = "aws", scope = { project = "project", environment = "prod", partition = "aws", account_id = "111111111111", region = "ca-central-1" }, selection = { interface_version = 1, environment = "prod", or = { apm = "datadog", log_analytics = "unselected", gitops = "eks_argocd_capability", artifact_registry = "amazon_ecr", event_streaming = "amazon_msk", metrics_storage = "amazon_managed_prometheus", visualization = "amazon_managed_grafana", secrets_management = "aws_secrets_manager", relational_database = "aurora_postgresql", ai_search = "unselected", siem = "unselected" }, and = { opentelemetry_adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false }, optional = { vault_dynamic_credentials = false, solarwinds_observability = false, bmc_helix = false }, sha256 = "2e6f0c60fb5e50b0fe7dbdc501a6a4aec4cd9f05570075ddf8e19463cb18cb0d" } }
  selection_receipt_candidate    = { edge = "E100", producer_commit = "0000000000000000000000000000000000000000", producer_tree = "0000000000000000000000000000000000000000", selection_sha256 = "2e6f0c60fb5e50b0fe7dbdc501a6a4aec4cd9f05570075ddf8e19463cb18cb0d", payload_sha256 = "b803a5e377a0c1339fadd427808ecc9c05f46a63c7c2f0d9fa0acfe6bde2f60c", expires_at = "2099-12-31T23:59:59Z" }
  monitoring_design = {
    keys                 = { data = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000002", logs = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000001", operations = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000003" }
    service_boundary_arn = "arn:aws:iam::111111111111:policy/project-prod-policy-boundary-service"
    pod_boundary_arn     = "arn:aws:iam::111111111111:policy/project-prod-policy-boundary-workload"
    metrics              = {}
  }
  managed_grafana = {
    grafana_version     = "10.4"
    cloudwatch_read     = true
    selection_reference = { interface_version = 1, environment = "prod", or = { apm = "datadog", log_analytics = "unselected", gitops = "eks_argocd_capability", artifact_registry = "amazon_ecr", event_streaming = "amazon_msk", metrics_storage = "amazon_managed_prometheus", visualization = "amazon_managed_grafana", secrets_management = "aws_secrets_manager", relational_database = "aurora_postgresql", ai_search = "unselected", siem = "unselected" }, and = { opentelemetry_adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false }, optional = { vault_dynamic_credentials = false, solarwinds_observability = false, bmc_helix = false }, sha256 = "2e6f0c60fb5e50b0fe7dbdc501a6a4aec4cd9f05570075ddf8e19463cb18cb0d" }
    network_binding = {
      vpc_id = "vpc-00000000000000001", account_id = "111111111111", region = "ca-central-1", partition = "aws"
      subnets = {
        subnet-00000000000000001 = { vpc_id = "vpc-00000000000000001", availability_zone_id = "cac1-az1", private = true, available_ipv4 = 100 }
        subnet-00000000000000002 = { vpc_id = "vpc-00000000000000001", availability_zone_id = "cac1-az2", private = true, available_ipv4 = 100 }
      }
      security_groups        = { sg-00000000000000041 = { vpc_id = "vpc-00000000000000001" } }
      workspace_endpoints    = { vpce-00000000000000001 = { vpc_id = "vpc-00000000000000001", service_name = "com.amazonaws.ca-central-1.grafana-workspace", endpoint_type = "Interface", state = "available", private_dns_enabled = true } }
      aps_workspace_endpoint = { id = "vpce-00000000000000002", vpc_id = "vpc-00000000000000001", service_name = "com.amazonaws.ca-central-1.aps-workspaces", endpoint_type = "Interface", state = "available", private_dns_enabled = true }
    }
    vpc_configuration       = { subnet_ids = ["subnet-00000000000000001", "subnet-00000000000000002"], security_group_ids = ["sg-00000000000000041"] }
    network_access_vpce_ids = ["vpce-00000000000000001"]
  }
}

run "the_dashboards_read_this_workspace" {
  command = plan
  assert {
    condition     = output.observability_units_candidate.managed_grafana["candidate"].query_workspace_arn == "arn:aws:aps:ca-central-1:111111111111:workspace/ws-00000000-0000-0000-0000-000000000001" && output.effective_selection_candidate.input_status.visualization == "BOUND_OFFLINE"
    error_message = "The managed workspace queries only the metrics of this root."
  }
}

run "managed_dashboards_that_are_not_selected_are_refused" {
  command = plan
  variables {
    w1_consumer_scope              = { project = "project", account_id = "111111111111" }
    technology_selection_reference = { cloud_provider = "aws", scope = { project = "project", environment = "prod", partition = "aws", account_id = "111111111111", region = "ca-central-1" }, selection = { interface_version = 1, environment = "prod", or = { apm = "datadog", log_analytics = "unselected", gitops = "eks_argocd_capability", artifact_registry = "amazon_ecr", event_streaming = "amazon_msk", metrics_storage = "amazon_managed_prometheus", visualization = "self_managed_grafana", secrets_management = "aws_secrets_manager", relational_database = "aurora_postgresql", ai_search = "unselected", siem = "unselected" }, and = { opentelemetry_adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false }, optional = { vault_dynamic_credentials = false, solarwinds_observability = false, bmc_helix = false }, sha256 = "b8ca0286b2a1ddd7ab7387c66a257c412729b6c12c631f07143a094edfedb76a" } }
    selection_receipt_candidate    = { edge = "E100", producer_commit = "0000000000000000000000000000000000000000", producer_tree = "0000000000000000000000000000000000000000", selection_sha256 = "b8ca0286b2a1ddd7ab7387c66a257c412729b6c12c631f07143a094edfedb76a", payload_sha256 = "0b42084af1f5f68666fde42dba530a54402df113ec21624bfd20c3a7d74902e3", expires_at = "2099-12-31T23:59:59Z" }
  }
  expect_failures = [var.managed_grafana]
}
