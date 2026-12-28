# gate preimpl-identities.tf var.vault_aws_dependencies == null
# Offline plan behind the gate: the unseal key and the role of Vault, only while Vault is selected. The repository keeps every gate closed. All identifiers are dummies.
mock_provider "aws" {
  mock_data "aws_iam_policy_document" {
    defaults = { json = "{\"Version\":\"2012-10-17\",\"Statement\":[]}" }
  }
}

variables {
  scope                          = { project = "project", environment = "prod", partition = "aws", account_id = "111111111111", region = "ca-central-1" }
  w1_consumer_scope              = { project = "project", account_id = "111111111111" }
  technology_selection_reference = { cloud_provider = "aws", scope = { project = "project", environment = "prod", partition = "aws", account_id = "111111111111", region = "ca-central-1" }, selection = { interface_version = 1, environment = "prod", or = { apm = "datadog", log_analytics = "unselected", gitops = "eks_argocd_capability", artifact_registry = "amazon_ecr", event_streaming = "amazon_msk", metrics_storage = "amazon_managed_prometheus", visualization = "self_managed_grafana", secrets_management = "hashicorp_vault", relational_database = "aurora_postgresql", ai_search = "unselected", siem = "unselected" }, and = { opentelemetry_adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false }, optional = { vault_dynamic_credentials = false, solarwinds_observability = false, bmc_helix = false }, sha256 = "13411c9ebaecc3723673f63c452cbf9a55ab5719343ee5a92b6392fd80af3759" } }
  selection_receipt_candidate    = { edge = "E102", producer_commit = "0000000000000000000000000000000000000000", producer_tree = "0000000000000000000000000000000000000000", selection_sha256 = "13411c9ebaecc3723673f63c452cbf9a55ab5719343ee5a92b6392fd80af3759", payload_sha256 = "1052bce9bb144dc8a6828416417340a4cdd99ee6b293c4bcf932e177da1ca33d", expires_at = "2099-12-31T23:59:59Z" }
  vault_aws_dependencies         = {}
}

run "vault_has_its_own_key_and_role" {
  command = plan
  assert {
    condition     = length(output.vault_aws_dependencies_candidate) == 1 && output.effective_selection_candidate.input_status.vault == "BOUND_OFFLINE"
    error_message = "The selected secret store has one unseal key and one role."
  }
}

run "vault_that_is_not_selected_is_refused" {
  command = plan
  variables {
    w1_consumer_scope              = { project = "project", account_id = "111111111111" }
    technology_selection_reference = { cloud_provider = "aws", scope = { project = "project", environment = "prod", partition = "aws", account_id = "111111111111", region = "ca-central-1" }, selection = { interface_version = 1, environment = "prod", or = { apm = "datadog", log_analytics = "unselected", gitops = "eks_argocd_capability", artifact_registry = "amazon_ecr", event_streaming = "amazon_msk", metrics_storage = "amazon_managed_prometheus", visualization = "self_managed_grafana", secrets_management = "aws_secrets_manager", relational_database = "aurora_postgresql", ai_search = "unselected", siem = "unselected" }, and = { opentelemetry_adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false }, optional = { vault_dynamic_credentials = false, solarwinds_observability = false, bmc_helix = false }, sha256 = "b8ca0286b2a1ddd7ab7387c66a257c412729b6c12c631f07143a094edfedb76a" } }
    selection_receipt_candidate    = { edge = "E102", producer_commit = "0000000000000000000000000000000000000000", producer_tree = "0000000000000000000000000000000000000000", selection_sha256 = "b8ca0286b2a1ddd7ab7387c66a257c412729b6c12c631f07143a094edfedb76a", payload_sha256 = "0b42084af1f5f68666fde42dba530a54402df113ec21624bfd20c3a7d74902e3", expires_at = "2099-12-31T23:59:59Z" }
  }
  expect_failures = [var.vault_aws_dependencies]
}
