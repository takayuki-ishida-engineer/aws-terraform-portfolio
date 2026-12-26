# gate postgres-cluster.tf var.postgres_design == null
# Offline plan behind the gate with the static address budget of the database subnets.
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
  address_plan = {
    scope = { project = "project", environment = "prod", partition = "aws", account_id = "111111111111", region = "ca-central-1" }
    subnets = {
      "database/db1" = { tier = "database", subnet_id = "subnet-00000000000000003", planning_status = "within_static_ceiling", planned_non_network_peak_ipv4 = 32, planned_remaining_ipv4 = 219, required_free_ipv4 = 64 }
      "database/db2" = { tier = "database", subnet_id = "subnet-00000000000000004", planning_status = "within_static_ceiling", planned_non_network_peak_ipv4 = 32, planned_remaining_ipv4 = 219, required_free_ipv4 = 64 }
    }
  }
}

run "the_database_fits_its_share" {
  command = plan
  assert {
    condition     = module.address_plan["this"].result.needed_ipv4 == 2 && module.address_plan["this"].result.tier == "database"
    error_message = "One instance per zone and one spare address are counted."
  }
}
