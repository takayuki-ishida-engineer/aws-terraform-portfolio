# gate database-access.tf var.database_access == null
# Offline plan behind the gate: subnets, security group and TLS parameters of the selected engine. The repository keeps every gate closed. All identifiers are dummies.
mock_provider "aws" {}

variables {
  scope                          = { project = "project", environment = "prod", partition = "aws", account_id = "111111111111", region = "ca-central-1" }
  w1_consumer_scope              = { project = "project", account_id = "111111111111" }
  technology_selection_reference = { cloud_provider = "aws", scope = { project = "project", environment = "prod", partition = "aws", account_id = "111111111111", region = "ca-central-1" }, selection = { interface_version = 1, environment = "prod", or = { apm = "datadog", log_analytics = "unselected", gitops = "eks_argocd_capability", artifact_registry = "amazon_ecr", event_streaming = "amazon_msk", metrics_storage = "amazon_managed_prometheus", visualization = "self_managed_grafana", secrets_management = "aws_secrets_manager", relational_database = "aurora_postgresql", ai_search = "unselected", siem = "unselected" }, and = { opentelemetry_adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false }, optional = { vault_dynamic_credentials = false, solarwinds_observability = false, bmc_helix = false }, sha256 = "b8ca0286b2a1ddd7ab7387c66a257c412729b6c12c631f07143a094edfedb76a" } }
  selection_receipt_candidate    = { edge = "E096", producer_commit = "0000000000000000000000000000000000000000", producer_tree = "0000000000000000000000000000000000000000", selection_sha256 = "b8ca0286b2a1ddd7ab7387c66a257c412729b6c12c631f07143a094edfedb76a", payload_sha256 = "0b42084af1f5f68666fde42dba530a54402df113ec21624bfd20c3a7d74902e3", expires_at = "2099-12-31T23:59:59Z" }
  database_network_reference = {
    interface_version = 1, scope = { project = "project", environment = "prod", partition = "aws", account_id = "111111111111", region = "ca-central-1" }, vpc_id = "vpc-00000000000000001"
    subnets = {
      "database/db1"     = { tier = "database", subnet_key = "db1", subnet_id = "subnet-00000000000000003", vpc_id = "vpc-00000000000000001", availability_zone = "ca-central-1a", availability_zone_id = "cac1-az1", route_table_id = "rtb-00000000000000003" }
      "database/db2"     = { tier = "database", subnet_key = "db2", subnet_id = "subnet-00000000000000004", vpc_id = "vpc-00000000000000001", availability_zone = "ca-central-1b", availability_zone_id = "cac1-az2", route_table_id = "rtb-00000000000000003" }
      "private/private1" = { tier = "private", subnet_key = "private1", subnet_id = "subnet-00000000000000001", vpc_id = "vpc-00000000000000001", availability_zone = "ca-central-1a", availability_zone_id = "cac1-az1", route_table_id = "rtb-00000000000000001" }
    }
  }
  database_compute_reference = {
    schema_version = 1, scope = { project = "project", environment = "prod", partition = "aws", account_id = "111111111111", region = "ca-central-1" }, vpc_id = "vpc-00000000000000001", cluster_name = "project-prod-eks"
    cluster_arn    = "arn:aws:eks:ca-central-1:111111111111:cluster/project-prod-eks", node_security_group_id = "sg-00000000000000002"
  }
  database_access = {
    engine                             = "aurora_postgresql"
    parameter_group_family             = "aurora-postgresql16"
    vpc_id                             = "vpc-00000000000000001"
    database_subnet_ids                = { db1 = "subnet-00000000000000003", db2 = "subnet-00000000000000004" }
    database_subnet_azs                = { db1 = "ca-central-1a", db2 = "ca-central-1b" }
    approved_source_security_group_ids = { eks-node = "sg-00000000000000002" }
  }
}

run "the_boundary_follows_the_references" {
  command = plan
  assert {
    condition     = output.database_access_candidate["candidate"].db_subnet_group_name == "project-prod-rds-subnets" && output.database_access_candidate["candidate"].client_tls_contract.client_sslmode == "verify-full"
    error_message = "The database subnets of two zones and the verified TLS contract are used."
  }
  assert {
    condition     = output.database_boundary_reference_candidate.status == "BLOCKED" && output.effective_selection_candidate.input_status.access == "BOUND_OFFLINE" && !output.effective_selection_candidate.activation_permitted
    error_message = "A complete input is no permission to activate anything."
  }
}

run "subnets_on_two_route_tables_are_refused" {
  command = plan
  variables {
    database_network_reference = {
      interface_version = 1, scope = { project = "project", environment = "prod", partition = "aws", account_id = "111111111111", region = "ca-central-1" }, vpc_id = "vpc-00000000000000001"
      subnets = {
        "database/db1" = { tier = "database", subnet_key = "db1", subnet_id = "subnet-00000000000000003", vpc_id = "vpc-00000000000000001", availability_zone = "ca-central-1a", availability_zone_id = "cac1-az1", route_table_id = "rtb-00000000000000003" }
        "database/db2" = { tier = "database", subnet_key = "db2", subnet_id = "subnet-00000000000000004", vpc_id = "vpc-00000000000000001", availability_zone = "ca-central-1b", availability_zone_id = "cac1-az2", route_table_id = "rtb-00000000000000004" }
      }
    }
  }
  expect_failures = [var.database_access]
}

run "the_engine_that_is_not_selected_is_refused" {
  command = plan
  variables {
    w1_consumer_scope              = { project = "project", account_id = "111111111111" }
    technology_selection_reference = { cloud_provider = "aws", scope = { project = "project", environment = "prod", partition = "aws", account_id = "111111111111", region = "ca-central-1" }, selection = { interface_version = 1, environment = "prod", or = { apm = "datadog", log_analytics = "unselected", gitops = "eks_argocd_capability", artifact_registry = "amazon_ecr", event_streaming = "amazon_msk", metrics_storage = "amazon_managed_prometheus", visualization = "self_managed_grafana", secrets_management = "aws_secrets_manager", relational_database = "rds_postgresql", ai_search = "unselected", siem = "unselected" }, and = { opentelemetry_adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false }, optional = { vault_dynamic_credentials = false, solarwinds_observability = false, bmc_helix = false }, sha256 = "c8eb872a921b092e0549308e8872a9b99f10312d9208307562cf1a9d05039963" } }
    selection_receipt_candidate    = { edge = "E096", producer_commit = "0000000000000000000000000000000000000000", producer_tree = "0000000000000000000000000000000000000000", selection_sha256 = "c8eb872a921b092e0549308e8872a9b99f10312d9208307562cf1a9d05039963", payload_sha256 = "03500f7f6871b7bf903638fed53ed4b5ece2f1b7e76bf8792332d53ab099b284", expires_at = "2099-12-31T23:59:59Z" }
  }
  expect_failures = [var.database_access]
}
