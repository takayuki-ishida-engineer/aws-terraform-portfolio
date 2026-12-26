# gate preimpl-event-integration.tf var.event_integration_adapter == null
# gate preimpl-observability.tf var.observability_signal_design == null
# gate preimpl-observability.tf var.telemetry_sources == null
# gate infra/modules/event_integration_adapter/variables.tf var.helix_route == null
# gate infra/stacks/observability/main.tf.json var.prepared_configuration == null
# gate infra/modules/observability_alarms/main.tf.json var.prepared_configuration == null
# Offline plan behind the gates: the event route to the selected operations service, for the primary alarm only. The repository keeps every gate closed. All identifiers are dummies.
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
  technology_selection_reference = { cloud_provider = "aws", scope = { project = "project", environment = "prod", partition = "aws", account_id = "111111111111", region = "ca-central-1" }, selection = { interface_version = 1, environment = "prod", or = { apm = "datadog", log_analytics = "unselected", gitops = "eks_argocd_capability", artifact_registry = "amazon_ecr", event_streaming = "amazon_msk", metrics_storage = "amazon_managed_prometheus", visualization = "self_managed_grafana", secrets_management = "aws_secrets_manager", relational_database = "aurora_postgresql", ai_search = "unselected", siem = "unselected" }, and = { opentelemetry_adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false }, optional = { vault_dynamic_credentials = false, solarwinds_observability = false, bmc_helix = true }, sha256 = "99d0b71f7581164d29939c0ce6ce78e0b999cb0fd2292bc24512eec8e71db202" } }
  selection_receipt_candidate    = { edge = "E100", producer_commit = "0000000000000000000000000000000000000000", producer_tree = "0000000000000000000000000000000000000000", selection_sha256 = "99d0b71f7581164d29939c0ce6ce78e0b999cb0fd2292bc24512eec8e71db202", payload_sha256 = "f54276085ee19bab3ce9248fa690dbb10dc4ec24f28df4de688f0dd98691c7b0", expires_at = "2099-12-31T23:59:59Z" }
  event_integration_adapter = {
    helix = {
      source_topic_arns = []
      helix_route       = { dispatch_rule_arn = "arn:aws:events:ca-central-1:111111111111:rule/project-prod-eventbus-ops/project-prod-rule-helix-dispatch", alarm_arns = ["arn:aws:cloudwatch:ca-central-1:111111111111:alarm:project-prod-primary-composite"], baseline_receipt_sha256 = "0000000000000000000000000000000000000000000000000000000000000000" }
      destination = {
        delivery_mode      = "bmc_helix_v2"
        endpoint_url       = "https://helix.example.invalid/events-service/api/v2.0/events"
        allowed_hosts      = ["helix.example.invalid"]
        secret_arn         = "arn:aws:secretsmanager:ca-central-1:111111111111:secret:/project/prod/vendor/helix-write-AbCdEf"
        secret_kms_key_arn = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000004"
        helix_readback     = { secret_arn = "arn:aws:secretsmanager:ca-central-1:111111111111:secret:/project/prod/vendor/helix-read-AbCdEf", secret_kms_key_arn = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000004", tenant_id = "synthetic-tenant", user_id = "synthetic-user", principal_id = "synthetic-principal", api_version = "v2.0/v1.0", owner_receipt_sha256 = "0000000000000000000000000000000000000000000000000000000000000000", visibility_receipt_sha256 = "0000000000000000000000000000000000000000000000000000000000000000" }
      }
      network           = { vpc_id = "vpc-00000000000000001", subnet_ids = ["subnet-00000000000000001", "subnet-00000000000000002"] }
      lambda_artifact   = { s3_bucket = "project-prod-s3-artifacts", s3_key = "lambda/event-forwarder.zip", s3_object_version = "synthetic-1" }
      alarm_topic_arn   = "arn:aws:sns:ca-central-1:111111111111:project-prod-eventbus-ops"
      queue_kms_key_arn = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000003"
      table_kms_key_arn = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000003"
      log_kms_key_arn   = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000001"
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
  telemetry_sources = { platform = "arn:aws:logs:ca-central-1:111111111111:log-group:/aws/eks/project-prod-eks/cluster", notification_routes = ["eventbridge"] }
}

run "the_primary_alarm_has_one_route" {
  command = plan
  assert {
    condition     = output.helix_queue_reference_candidate.queue_ref.queue_kms_key_arn == "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000003" && output.effective_selection_candidate.input_status.helix == "BLOCKED_CONTEXT"
    error_message = "The queue uses the operations key, and the route waits for its own decision."
  }
}

run "another_alarm_is_refused" {
  command = plan
  variables {
    event_integration_adapter = {
      helix = {
        source_topic_arns = []
        helix_route       = { dispatch_rule_arn = "arn:aws:events:ca-central-1:111111111111:rule/project-prod-eventbus-ops/project-prod-rule-helix-dispatch", alarm_arns = ["arn:aws:cloudwatch:ca-central-1:111111111111:alarm:project-prod-other-composite"], baseline_receipt_sha256 = "0000000000000000000000000000000000000000000000000000000000000000" }
        destination = {
          delivery_mode      = "bmc_helix_v2"
          endpoint_url       = "https://helix.example.invalid/events-service/api/v2.0/events"
          allowed_hosts      = ["helix.example.invalid"]
          secret_arn         = "arn:aws:secretsmanager:ca-central-1:111111111111:secret:/project/prod/vendor/helix-write-AbCdEf"
          secret_kms_key_arn = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000004"
          helix_readback     = { secret_arn = "arn:aws:secretsmanager:ca-central-1:111111111111:secret:/project/prod/vendor/helix-read-AbCdEf", secret_kms_key_arn = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000004", tenant_id = "synthetic-tenant", user_id = "synthetic-user", principal_id = "synthetic-principal", api_version = "v2.0/v1.0", owner_receipt_sha256 = "0000000000000000000000000000000000000000000000000000000000000000", visibility_receipt_sha256 = "0000000000000000000000000000000000000000000000000000000000000000" }
        }
        network           = { vpc_id = "vpc-00000000000000001", subnet_ids = ["subnet-00000000000000001", "subnet-00000000000000002"] }
        lambda_artifact   = { s3_bucket = "project-prod-s3-artifacts", s3_key = "lambda/event-forwarder.zip", s3_object_version = "synthetic-1" }
        alarm_topic_arn   = "arn:aws:sns:ca-central-1:111111111111:project-prod-eventbus-ops"
        queue_kms_key_arn = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000003"
        table_kms_key_arn = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000003"
        log_kms_key_arn   = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000001"
      }
    }
  }
  expect_failures = [output.effective_selection_candidate]
}
