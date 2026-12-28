# gate postgres-cluster.tf var.postgres_design == null
# Offline plan behind the gate. The repository keeps the gate closed.
mock_provider "aws" {}

variables {
  scope                          = { project = "project", environment = "prod", partition = "aws", account_id = "111111111111", region = "ca-central-1" }
  w1_consumer_scope              = { project = "project", account_id = "111111111111" }
  technology_selection_reference = { cloud_provider = "aws", scope = { project = "project", environment = "prod", partition = "aws", account_id = "111111111111", region = "ca-central-1" }, selection = { interface_version = 1, environment = "prod", or = { apm = "datadog", log_analytics = "unselected", gitops = "eks_argocd_capability", artifact_registry = "amazon_ecr", event_streaming = "amazon_msk", metrics_storage = "amazon_managed_prometheus", visualization = "self_managed_grafana", secrets_management = "aws_secrets_manager", relational_database = "aurora_postgresql", ai_search = "unselected", siem = "unselected" }, and = { opentelemetry_adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false }, optional = { vault_dynamic_credentials = false, solarwinds_observability = false, bmc_helix = false }, sha256 = "b8ca0286b2a1ddd7ab7387c66a257c412729b6c12c631f07143a094edfedb76a" } }
  selection_receipt_candidate    = { edge = "E096", producer_commit = "0000000000000000000000000000000000000000", producer_tree = "0000000000000000000000000000000000000000", selection_sha256 = "b8ca0286b2a1ddd7ab7387c66a257c412729b6c12c631f07143a094edfedb76a", payload_sha256 = "0b42084af1f5f68666fde42dba530a54402df113ec21624bfd20c3a7d74902e3", expires_at = "2099-12-31T23:59:59Z" }
  postgres_design = {
    engine_version = "16.6"
    database_name  = "orders"
    keys = {
      data   = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000002"
      secret = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000004"
      logs   = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000001"
    }
    network = { subnet_group_name = "project-prod-database", security_group_id = "sg-0123456789abcdef0" }
    instances = {
      a = { instance_class = "db.r7g.large", availability_zone = "ca-central-1a", promotion_tier = 0 }
      b = { instance_class = "db.r7g.large", availability_zone = "ca-central-1b", promotion_tier = 1 }
    }
    backup       = { owner = "aws_backup", retention_days = 35 }
    boundary_arn = "arn:aws:iam::111111111111:policy/project-prod-policy-boundary-service"
  }
}

run "database_is_wired" {
  command = plan
  assert {
    condition     = output.postgres_candidate.cluster.identifier == "project-prod-aurora" && output.postgres_candidate.cluster.tls_mode == "verify-full" && output.postgres_candidate.cluster.backup.owner == "aws_backup"
    error_message = "The root passes the reviewed design unchanged."
  }
}

run "a_cluster_that_is_not_selected_is_refused" {
  command = plan
  variables {
    w1_consumer_scope              = { project = "project", account_id = "111111111111" }
    technology_selection_reference = { cloud_provider = "aws", scope = { project = "project", environment = "prod", partition = "aws", account_id = "111111111111", region = "ca-central-1" }, selection = { interface_version = 1, environment = "prod", or = { apm = "datadog", log_analytics = "unselected", gitops = "eks_argocd_capability", artifact_registry = "amazon_ecr", event_streaming = "amazon_msk", metrics_storage = "amazon_managed_prometheus", visualization = "self_managed_grafana", secrets_management = "aws_secrets_manager", relational_database = "rds_postgresql", ai_search = "unselected", siem = "unselected" }, and = { opentelemetry_adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false }, optional = { vault_dynamic_credentials = false, solarwinds_observability = false, bmc_helix = false }, sha256 = "c8eb872a921b092e0549308e8872a9b99f10312d9208307562cf1a9d05039963" } }
    selection_receipt_candidate    = { edge = "E096", producer_commit = "0000000000000000000000000000000000000000", producer_tree = "0000000000000000000000000000000000000000", selection_sha256 = "c8eb872a921b092e0549308e8872a9b99f10312d9208307562cf1a9d05039963", payload_sha256 = "03500f7f6871b7bf903638fed53ed4b5ece2f1b7e76bf8792332d53ab099b284", expires_at = "2099-12-31T23:59:59Z" }
  }
  expect_failures = [var.postgres_design]
}
