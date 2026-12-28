# gate preimpl-kafka.tf var.self_managed_kafka == null
# Offline plan behind the gate: the catalog of the self managed cluster in Kubernetes. The repository keeps every gate closed. All identifiers are dummies.
mock_provider "aws" {}

variables {
  scope                          = { project = "project", environment = "prod", partition = "aws", account_id = "111111111111", region = "ca-central-1" }
  w1_consumer_scope              = { project = "project", account_id = "111111111111" }
  technology_selection_reference = { cloud_provider = "aws", scope = { project = "project", environment = "prod", partition = "aws", account_id = "111111111111", region = "ca-central-1" }, selection = { interface_version = 1, environment = "prod", or = { apm = "datadog", log_analytics = "unselected", gitops = "eks_argocd_capability", artifact_registry = "amazon_ecr", event_streaming = "self_managed_kafka", metrics_storage = "amazon_managed_prometheus", visualization = "self_managed_grafana", secrets_management = "aws_secrets_manager", relational_database = "aurora_postgresql", ai_search = "unselected", siem = "unselected" }, and = { opentelemetry_adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false }, optional = { vault_dynamic_credentials = false, solarwinds_observability = false, bmc_helix = false }, sha256 = "fe252590cb826b512b8b40b4c61628632af272325f0cce92bcb7749e1b34374e" } }
  selection_receipt_candidate    = { edge = "E094", producer_commit = "0000000000000000000000000000000000000000", producer_tree = "0000000000000000000000000000000000000000", selection_sha256 = "fe252590cb826b512b8b40b4c61628632af272325f0cce92bcb7749e1b34374e", payload_sha256 = "c0600f0f4b3bd3fcc72de4dc5937fbc417af3081c090c21cc74bd948e8fe52c2", expires_at = "2099-12-31T23:59:59Z" }
  operator_inputs                = { topic_catalog = { orders = "routes.d/orders.yaml" } }
  self_managed_kafka = {
    selection_reference  = { interface_version = 1, environment = "prod", or = { apm = "datadog", log_analytics = "unselected", gitops = "eks_argocd_capability", artifact_registry = "amazon_ecr", event_streaming = "self_managed_kafka", metrics_storage = "amazon_managed_prometheus", visualization = "self_managed_grafana", secrets_management = "aws_secrets_manager", relational_database = "aurora_postgresql", ai_search = "unselected", siem = "unselected" }, and = { opentelemetry_adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false }, optional = { vault_dynamic_credentials = false, solarwinds_observability = false, bmc_helix = false }, sha256 = "fe252590cb826b512b8b40b4c61628632af272325f0cce92bcb7749e1b34374e" }
    route_catalog_sha256 = "1111111111111111111111111111111111111111111111111111111111111111"
    routes               = { orders = { topics = ["orders"], requires_connect = false, requires_flink = false, replay_source_ref = "replay/orders" } }
    topics               = { orders = { partitions = 6, retention_ms = 604800000, cleanup_policy = "delete" } }
  }
}

run "the_cluster_is_reached_with_client_certificates" {
  command = plan
  assert {
    condition     = output.self_managed_kafka_candidate.authentication == "mtls" && output.self_managed_kafka_candidate.expected_bootstrap_servers == "project-kafka-kafka-bootstrap.kafka.svc.cluster.local:9093" && !output.self_managed_kafka_candidate.activation_permitted
    error_message = "Clients use the inner address with mutual TLS."
  }
}

run "a_topic_without_a_route_is_refused" {
  command = plan
  variables {
    self_managed_kafka = {
      selection_reference  = { interface_version = 1, environment = "prod", or = { apm = "datadog", log_analytics = "unselected", gitops = "eks_argocd_capability", artifact_registry = "amazon_ecr", event_streaming = "self_managed_kafka", metrics_storage = "amazon_managed_prometheus", visualization = "self_managed_grafana", secrets_management = "aws_secrets_manager", relational_database = "aurora_postgresql", ai_search = "unselected", siem = "unselected" }, and = { opentelemetry_adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false }, optional = { vault_dynamic_credentials = false, solarwinds_observability = false, bmc_helix = false }, sha256 = "fe252590cb826b512b8b40b4c61628632af272325f0cce92bcb7749e1b34374e" }
      route_catalog_sha256 = "1111111111111111111111111111111111111111111111111111111111111111"
      routes               = { orders = { topics = ["orders"], requires_connect = false, requires_flink = false, replay_source_ref = "replay/orders" } }
      topics               = { orders = { partitions = 6, retention_ms = 604800000, cleanup_policy = "delete" }, other = { partitions = 1, retention_ms = 1, cleanup_policy = "compact" } }
    }
  }
  expect_failures = [var.self_managed_kafka]
}
