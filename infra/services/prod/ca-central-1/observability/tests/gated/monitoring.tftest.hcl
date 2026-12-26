# gate monitoring.tf var.monitoring_design == null
# Offline plan behind the gate. The repository keeps the gate closed.
mock_provider "aws" {}

variables {
  scope                          = { project = "project", environment = "prod", partition = "aws", account_id = "111111111111", region = "ca-central-1" }
  w1_consumer_scope              = { project = "project", account_id = "111111111111" }
  technology_selection_reference = { cloud_provider = "aws", scope = { project = "project", environment = "prod", partition = "aws", account_id = "111111111111", region = "ca-central-1" }, selection = { interface_version = 1, environment = "prod", or = { apm = "datadog", log_analytics = "unselected", gitops = "eks_argocd_capability", artifact_registry = "amazon_ecr", event_streaming = "amazon_msk", metrics_storage = "amazon_managed_prometheus", visualization = "self_managed_grafana", secrets_management = "aws_secrets_manager", relational_database = "aurora_postgresql", ai_search = "unselected", siem = "unselected" }, and = { opentelemetry_adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false }, optional = { vault_dynamic_credentials = false, solarwinds_observability = false, bmc_helix = false }, sha256 = "b8ca0286b2a1ddd7ab7387c66a257c412729b6c12c631f07143a094edfedb76a" } }
  selection_receipt_candidate    = { edge = "E100", producer_commit = "0000000000000000000000000000000000000000", producer_tree = "0000000000000000000000000000000000000000", selection_sha256 = "b8ca0286b2a1ddd7ab7387c66a257c412729b6c12c631f07143a094edfedb76a", payload_sha256 = "0b42084af1f5f68666fde42dba530a54402df113ec21624bfd20c3a7d74902e3", expires_at = "2099-12-31T23:59:59Z" }
  monitoring_design = {
    keys = {
      data       = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000002"
      logs       = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000001"
      operations = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000003"
    }
    service_boundary_arn = "arn:aws:iam::111111111111:policy/project-prod-policy-boundary-service"
    pod_boundary_arn     = "arn:aws:iam::111111111111:policy/project-prod-policy-boundary-workload"
    alarms               = { resources = { database_cluster = "project-prod-aurora" } }
    canaries = {
      runtime = { version = "syn-nodejs-puppeteer-19.0", review_before = "2027-06-30T00:00:00Z" }
      script  = { bucket_name = "project-prod-s3-artifacts", key = "canary/health.zip", version_id = "synthetic-v1" }
      checks  = { api = { endpoint = "https://api.example.invalid/health" } }
    }
    log_archive    = { log_groups = { api = "/project/prod/api" } }
    metrics        = {}
    cluster_alerts = { cluster_name = "project-prod-eks", namespace = "monitoring", service_account = "project-alertmanager" }
  }
}

run "every_part_is_wired_and_quiet" {
  command = plan
  assert {
    condition     = join(",", output.monitoring_candidate.alarms.groups) == "project-prod-alarm-group-database" && !output.monitoring_candidate.canaries.running["api"] && length(output.monitoring_candidate.log_archive.subscriptions) == 0 && output.monitoring_candidate.cluster_alerts.state == "STOPPED"
    error_message = "All parts exist and wait for their activation."
  }
  assert {
    condition     = contains(keys(output.monitoring_candidate.alarms.not_created), "streaming") && output.monitoring_candidate.trace_collector_role == null
    error_message = "Missing groups are named, and without a selection there is no X-Ray role."
  }
}
