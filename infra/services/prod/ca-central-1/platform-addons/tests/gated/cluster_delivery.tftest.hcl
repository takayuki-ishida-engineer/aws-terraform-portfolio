# gate cluster-delivery.tf var.cluster_delivery == null
# Offline plan behind the gate. The repository keeps the gate closed.
mock_provider "aws" {}

variables {
  scope                          = { project = "project", environment = "prod", partition = "aws", account_id = "111111111111", region = "ca-central-1" }
  w1_consumer_scope              = { project = "project", account_id = "111111111111" }
  technology_selection_reference = { cloud_provider = "aws", scope = { project = "project", environment = "prod", partition = "aws", account_id = "111111111111", region = "ca-central-1" }, selection = { interface_version = 1, environment = "prod", or = { apm = "datadog", log_analytics = "unselected", gitops = "eks_argocd_capability", artifact_registry = "amazon_ecr", event_streaming = "amazon_msk", metrics_storage = "amazon_managed_prometheus", visualization = "self_managed_grafana", secrets_management = "aws_secrets_manager", relational_database = "aurora_postgresql", ai_search = "unselected", siem = "unselected" }, and = { opentelemetry_adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false }, optional = { vault_dynamic_credentials = false, solarwinds_observability = false, bmc_helix = false }, sha256 = "b8ca0286b2a1ddd7ab7387c66a257c412729b6c12c631f07143a094edfedb76a" } }
  selection_receipt_candidate    = { edge = "E102", producer_commit = "0000000000000000000000000000000000000000", producer_tree = "0000000000000000000000000000000000000000", selection_sha256 = "b8ca0286b2a1ddd7ab7387c66a257c412729b6c12c631f07143a094edfedb76a", payload_sha256 = "0b42084af1f5f68666fde42dba530a54402df113ec21624bfd20c3a7d74902e3", expires_at = "2099-12-31T23:59:59Z" }
  cluster_delivery = {
    boundary_arn     = "arn:aws:iam::111111111111:policy/project-prod-policy-boundary-service"
    vpc_endpoint_ids = ["vpce-0123456789abcdef0"]
    identity = {
      instance_arn       = "arn:aws:sso:::instance/ssoins-0123456789abcdef"
      region             = "ca-central-1"
      viewer_group_ids   = ["00000000-0000-0000-0000-000000000001"]
      operator_group_ids = ["00000000-0000-0000-0000-000000000002"]
    }
    admission_receipt = {
      policies      = ["protected-namespaces", "protected-definitions", "argocd-applications", "argo-workload-destinations", "workload-subresources"]
      bundle_sha256 = "0000000000000000000000000000000000000000000000000000000000000000"
    }
    access_entries = { mwaa-dbt = "arn:aws:iam::111111111111:role/project-prod-role-mwaa" }
  }
}

run "delivery_and_access_are_wired" {
  command = plan
  assert {
    condition     = join(",", output.cluster_delivery_candidate.delivery.namespaces) == "project-app,project-data" && output.cluster_delivery_candidate.groups["mwaa-dbt"] == "portfolio:mwaa-dbt"
    error_message = "Argo CD reaches the two workload namespaces, and MWAA gets its own group."
  }
}

run "delivery_without_its_selection_is_refused" {
  command = plan
  variables {
    w1_consumer_scope              = { project = "project", account_id = "111111111111" }
    technology_selection_reference = { cloud_provider = "aws", scope = { project = "project", environment = "prod", partition = "aws", account_id = "111111111111", region = "ca-central-1" }, selection = { interface_version = 1, environment = "prod", or = { apm = "datadog", log_analytics = "unselected", gitops = "flux_cd", artifact_registry = "amazon_ecr", event_streaming = "amazon_msk", metrics_storage = "amazon_managed_prometheus", visualization = "self_managed_grafana", secrets_management = "aws_secrets_manager", relational_database = "aurora_postgresql", ai_search = "unselected", siem = "unselected" }, and = { opentelemetry_adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false }, optional = { vault_dynamic_credentials = false, solarwinds_observability = false, bmc_helix = false }, sha256 = "c261d76fe099f075c5d6729bfa2c73dcdd57ff443c1579caa13789c2df583e2c" } }
    selection_receipt_candidate    = { edge = "E102", producer_commit = "0000000000000000000000000000000000000000", producer_tree = "0000000000000000000000000000000000000000", selection_sha256 = "c261d76fe099f075c5d6729bfa2c73dcdd57ff443c1579caa13789c2df583e2c", payload_sha256 = "f498392b22f1e8a35054aaa581717a57ed8088b41360200264cdc99efab37b37", expires_at = "2099-12-31T23:59:59Z" }
  }
  expect_failures = [var.cluster_delivery]
}
