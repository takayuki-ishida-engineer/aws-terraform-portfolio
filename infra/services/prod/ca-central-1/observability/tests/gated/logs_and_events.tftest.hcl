# gate preimpl-observability.tf var.cloudwatch_observability_addon == null
# gate preimpl-log-analytics.tf var.log_analytics_collection == null
# gate preimpl-event-integration.tf var.event_integration_adapter == null
# gate preimpl-observability.tf var.observability_signal_design == null
# gate preimpl-observability.tf var.log_stream_forwarder == null
# gate preimpl-observability.tf var.telemetry_sources == null
# gate infra/stacks/observability/main.tf.json var.prepared_configuration == null
# gate infra/modules/observability_alarms/main.tf.json var.prepared_configuration == null
# Offline plan behind the gates: cluster metrics, log search, the event adapter and the primary alarm with its topic. The repository keeps every gate closed. All identifiers are dummies.
mock_provider "aws" {
  mock_data "aws_iam_policy_document" {
    defaults = { json = "{\"Version\":\"2012-10-17\",\"Statement\":[]}" }
  }
}

override_resource {
  target          = module.composition.module.observability_alarms.aws_cloudwatch_composite_alarm.this
  override_during = plan
  values          = { arn = "arn:aws:cloudwatch:ca-central-1:111111111111:alarm:project-prod-primary-composite" }
}

variables {
  scope                          = { project = "project", environment = "prod", partition = "aws", account_id = "111111111111", region = "ca-central-1" }
  w1_consumer_scope              = { project = "project", account_id = "111111111111" }
  technology_selection_reference = { cloud_provider = "aws", scope = { project = "project", environment = "prod", partition = "aws", account_id = "111111111111", region = "ca-central-1" }, selection = { interface_version = 1, environment = "prod", or = { apm = "datadog", log_analytics = "amazon_opensearch", gitops = "eks_argocd_capability", artifact_registry = "amazon_ecr", event_streaming = "amazon_msk", metrics_storage = "amazon_managed_prometheus", visualization = "self_managed_grafana", secrets_management = "aws_secrets_manager", relational_database = "aurora_postgresql", ai_search = "unselected", siem = "unselected" }, and = { opentelemetry_adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = true }, optional = { vault_dynamic_credentials = false, solarwinds_observability = false, bmc_helix = false }, sha256 = "cb3d846bb5e79c0fba3b7e1e9838337a6994410c6fcd6782e6d701c5c267f506" } }
  selection_receipt_candidate    = { edge = "E100", producer_commit = "0000000000000000000000000000000000000000", producer_tree = "0000000000000000000000000000000000000000", selection_sha256 = "cb3d846bb5e79c0fba3b7e1e9838337a6994410c6fcd6782e6d701c5c267f506", payload_sha256 = "c125e77f0d0f3c4bebcf1af9112a3aeadf4809ee8ce70610f734f75078f14b93", expires_at = "2099-12-31T23:59:59Z" }
  cloudwatch_observability_addon = { addon_version = "v7.0.1-eksbuild.1", application_signals = false, selection_reference = { interface_version = 1, environment = "prod", or = { apm = "datadog", log_analytics = "amazon_opensearch", gitops = "eks_argocd_capability", artifact_registry = "amazon_ecr", event_streaming = "amazon_msk", metrics_storage = "amazon_managed_prometheus", visualization = "self_managed_grafana", secrets_management = "aws_secrets_manager", relational_database = "aurora_postgresql", ai_search = "unselected", siem = "unselected" }, and = { opentelemetry_adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = true }, optional = { vault_dynamic_credentials = false, solarwinds_observability = false, bmc_helix = false }, sha256 = "cb3d846bb5e79c0fba3b7e1e9838337a6994410c6fcd6782e6d701c5c267f506" } }
  log_analytics_collection = {
    kms_key_arn = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000002"
    network     = { vpc_id = "vpc-00000000000000001", subnet_ids = ["subnet-00000000000000001", "subnet-00000000000000002"], approved_source_security_group_ids = { firehose = "sg-00000000000000031" } }
  }
  log_stream_forwarder = {
    logs = {
      destination             = "opensearchserverless"
      opensearch_serverless   = { index_name = "platform-logs", subnet_ids = ["subnet-00000000000000001", "subnet-00000000000000002"], security_group_ids = ["sg-00000000000000031"] }
      backup_bucket_arn       = "arn:aws:s3:::project-prod-s3-delivery-failures"
      kms_key_arn             = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000001"
      log_group_subscriptions = { api = { log_group_name = "/project/prod/api" } }
    }
  }
  event_integration_adapter = {
    pagerduty = {
      source_topic_arns = ["arn:aws:sns:ca-central-1:111111111111:project-prod-sns-alerts"]
      destination       = { delivery_mode = "pagerduty_v2", endpoint_url = "https://events.pagerduty.com/v2/enqueue", allowed_hosts = ["events.pagerduty.com"], secret_arn = "arn:aws:secretsmanager:ca-central-1:111111111111:secret:/project/prod/vendor/pagerduty-AbCdEf" }
      network           = { vpc_id = "vpc-00000000000000001", subnet_ids = ["subnet-00000000000000001", "subnet-00000000000000002"] }
      lambda_artifact   = { s3_bucket = "project-prod-s3-artifacts", s3_key = "lambda/event-forwarder.zip", s3_object_version = "synthetic-1" }
      alarm_topic_arn   = "arn:aws:sns:ca-central-1:111111111111:project-prod-sns-operations"
      queue_kms_key_arn = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000003"
    }
  }
  observability_signal_design = {
    name           = "project-prod-primary"
    namespace      = "AWS/ApiGateway"
    metric_name    = "5XXError"
    dimensions     = { ApiName = "project-prod-apigw-rest" }
    threshold      = 10
    suppressor_arn = "arn:aws:cloudwatch:ca-central-1:111111111111:alarm:project-prod-maintenance"
  }
  telemetry_sources = {
    platform            = "arn:aws:logs:ca-central-1:111111111111:log-group:/aws/eks/project-prod-eks/cluster"
    notification_routes = ["sns"]
    alarm_topic_design  = { topic_name = "project-prod-sns-alerts", ops_key_arn = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000003" }
  }
}

run "logs_events_and_the_primary_alarm_are_wired" {
  command = plan
  assert {
    condition     = output.effective_selection_candidate.input_status.log_analytics_collection == "BOUND_OFFLINE" && output.effective_selection_candidate.input_status.log_stream_forwarder == "BOUND_OFFLINE" && output.effective_selection_candidate.input_status.cloudwatch_observability_addon == "BOUND_OFFLINE"
    error_message = "The selected log search has its collection and its only writer."
  }
  assert {
    condition     = output.signal_configuration_candidate.composite_alarm.name == "project-prod-primary-composite" && !output.signal_configuration_candidate.composite_alarm.actions_enabled
    error_message = "The primary alarm exists and starts without actions."
  }
  assert {
    condition     = join(",", output.telemetry_reference_candidate.telemetry_ref.log_group_arns) == "arn:aws:logs:ca-central-1:111111111111:log-group:/aws/eks/project-prod-eks/cluster" && !output.telemetry_reference_candidate.activation_permitted
    error_message = "The log sources are handed over with their exact names."
  }
}

run "an_addon_version_that_is_not_adopted_is_refused" {
  command = plan
  variables {
    cloudwatch_observability_addon = { application_signals = false, addon_version = "v8.0.1-eksbuild.1", selection_reference = { interface_version = 1, environment = "prod", or = { apm = "datadog", log_analytics = "amazon_opensearch", gitops = "eks_argocd_capability", artifact_registry = "amazon_ecr", event_streaming = "amazon_msk", metrics_storage = "amazon_managed_prometheus", visualization = "self_managed_grafana", secrets_management = "aws_secrets_manager", relational_database = "aurora_postgresql", ai_search = "unselected", siem = "unselected" }, and = { opentelemetry_adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = true }, optional = { vault_dynamic_credentials = false, solarwinds_observability = false, bmc_helix = false }, sha256 = "cb3d846bb5e79c0fba3b7e1e9838337a6994410c6fcd6782e6d701c5c267f506" } }
  }
  expect_failures = [var.cloudwatch_observability_addon]
}

run "a_destination_that_is_not_selected_is_refused" {
  command = plan
  variables {
    log_stream_forwarder = {
      logs = { destination = "splunk", splunk = { hec_endpoint = "https://hec.example.invalid:8088" }, destination_secret_arn = "arn:aws:secretsmanager:ca-central-1:111111111111:secret:/project/prod/vendor/splunk-hec-AbCdEf", backup_bucket_arn = "arn:aws:s3:::project-prod-s3-delivery-failures", kms_key_arn = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000001" }
    }
  }
  expect_failures = [var.log_stream_forwarder]
}

run "a_topic_without_its_design_is_refused" {
  command = plan
  variables {
    telemetry_sources = { platform = "arn:aws:logs:ca-central-1:111111111111:log-group:/aws/eks/project-prod-eks/cluster", notification_routes = ["sns"] }
  }
  expect_failures = [var.telemetry_sources]
}
