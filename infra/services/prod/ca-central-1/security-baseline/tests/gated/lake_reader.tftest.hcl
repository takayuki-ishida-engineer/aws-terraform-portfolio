# gate detection.tf var.detection_design == null
# Offline plan behind the gate: the selected SIEM is the only reader of the Security Lake. The repository keeps every gate closed. All identifiers are dummies.
mock_provider "aws" {}

override_resource {
  target          = module.security_lake_collection["this"].aws_securitylake_data_lake.this
  override_during = plan
  values          = { arn = "arn:aws:securitylake:ca-central-1:111111111111:data-lake/default", s3_bucket_arn = "arn:aws:s3:::aws-security-data-lake-ca-central-1-synthetic" }
}
override_resource {
  target          = module.security_lake_subscriber.aws_securitylake_subscriber_notification.this
  override_during = plan
  values          = { subscriber_endpoint = "arn:aws:sqs:ca-central-1:111111111111:AmazonSecurityLake-synthetic-Main-Queue" }
}

variables {
  scope                          = { project = "project", environment = "prod", partition = "aws", account_id = "111111111111", region = "ca-central-1" }
  w1_consumer_scope              = { project = "project", account_id = "111111111111" }
  technology_selection_reference = { cloud_provider = "aws", scope = { project = "project", environment = "prod", partition = "aws", account_id = "111111111111", region = "ca-central-1" }, selection = { interface_version = 1, environment = "prod", or = { apm = "datadog", log_analytics = "unselected", gitops = "eks_argocd_capability", artifact_registry = "amazon_ecr", event_streaming = "amazon_msk", metrics_storage = "amazon_managed_prometheus", visualization = "self_managed_grafana", secrets_management = "aws_secrets_manager", relational_database = "aurora_postgresql", ai_search = "unselected", siem = "splunk_enterprise_security" }, and = { opentelemetry_adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false }, optional = { vault_dynamic_credentials = false, solarwinds_observability = false, bmc_helix = false }, sha256 = "426a80b3890cd484b92b793d1c3a8fe7ea9904d3768af5e640cd36294c092b0b" } }
  selection_receipt_candidate    = { edge = "E105", producer_commit = "0000000000000000000000000000000000000000", producer_tree = "0000000000000000000000000000000000000000", selection_sha256 = "426a80b3890cd484b92b793d1c3a8fe7ea9904d3768af5e640cd36294c092b0b", payload_sha256 = "5b2c1ff197478809a3e6fad2b250acfa5a821a8360d08977e5e4f66b5eff6e3f", expires_at = "2099-12-31T23:59:59Z" }
  detection_design = {
    detector_id           = "00000000000000000000000000000000"
    logs_key_arn          = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000001"
    sensitive_bucket_arns = ["arn:aws:s3:::project-prod-s3-app-data"]
    boundary_arn          = "arn:aws:iam::111111111111:policy/project-prod-policy-boundary-service"
    lake = {
      kms_key_arn = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000004"
      subscriber  = { vendor = "splunk_enterprise_security", subscriber_account_id = "222222222222", external_id = "synthetic-external-id", source_names = ["VPC_FLOW", "SH_FINDINGS"] }
    }
  }
}

run "the_selected_service_reads_the_lake" {
  command = plan
  assert {
    condition     = output.detection_candidate.lake_reader["candidate"].data_lake_arn == "arn:aws:securitylake:ca-central-1:111111111111:data-lake/default" && output.detection_candidate.lake_reader["candidate"].vendor == "splunk_enterprise_security" && output.detection_candidate.lake_reader["candidate"].notification_mode == "SQS"
    error_message = "The reader gets the lake of this root and is told of new objects by a queue."
  }
}

run "a_reader_that_is_not_selected_is_refused" {
  command = plan
  variables {
    detection_design = {
      detector_id           = "00000000000000000000000000000000"
      logs_key_arn          = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000001"
      sensitive_bucket_arns = ["arn:aws:s3:::project-prod-s3-app-data"]
      boundary_arn          = "arn:aws:iam::111111111111:policy/project-prod-policy-boundary-service"
      lake = {
        kms_key_arn = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000004"
        subscriber  = { vendor = "elastic_security", subscriber_account_id = "222222222222", external_id = "synthetic-external-id", source_names = ["VPC_FLOW"] }
      }
    }
  }
  expect_failures = [var.detection_design]
}

run "a_source_that_the_lake_does_not_collect_is_refused" {
  command = plan
  variables {
    detection_design = {
      detector_id           = "00000000000000000000000000000000"
      logs_key_arn          = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000001"
      sensitive_bucket_arns = ["arn:aws:s3:::project-prod-s3-app-data"]
      boundary_arn          = "arn:aws:iam::111111111111:policy/project-prod-policy-boundary-service"
      lake = {
        kms_key_arn = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000004"
        subscriber  = { vendor = "splunk_enterprise_security", subscriber_account_id = "222222222222", external_id = "synthetic-external-id", source_names = ["CLOUD_TRAIL_MGMT"] }
      }
    }
  }
  expect_failures = [var.detection_design]
}
