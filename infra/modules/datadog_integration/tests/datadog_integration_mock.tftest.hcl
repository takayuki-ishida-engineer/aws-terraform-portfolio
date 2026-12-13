# Pre-implementation native test candidate (pass 11, not run). Mock providers only; no
# Datadog organization, key or AWS account is used.
mock_provider "aws" {
  mock_data "aws_iam_policy_document" {
    defaults = { json = "{\"Version\":\"2012-10-17\",\"Statement\":[]}" }
  }
}

mock_provider "datadog" {
  mock_data "datadog_integration_aws_iam_permissions_standard" {
    defaults = { iam_permissions = ["cloudwatch:GetMetricData", "cloudwatch:ListMetrics", "tag:GetResources"] }
  }
  mock_resource "datadog_integration_aws_external_id" {
    defaults = { id = "0123456789abcdef0123456789abcdef" }
  }
}

variables {
  project     = "test"
  environment = "stg"
  aws = {
    account_id             = "111111111111"
    regions                = ["ca-central-1"]
    datadog_principal_arns = ["arn:aws:iam::222222222222:root"]
  }
  service = { name = "test-sample-api" }
}

run "integration_index_and_monitors" {
  command = plan
  assert {
    condition     = datadog_integration_aws_account.this.auth_config[0].aws_auth_config_role[0].role_name == "test-stg-role-datadog"
    error_message = "Datadog assumes the module role by role delegation."
  }
  assert {
    condition     = datadog_logs_index.this.name == "test-stg-main" && datadog_logs_index.this.retention_days == 15 && datadog_logs_index.this.filter[0].query == "env:stg"
    error_message = "The environment index keeps 15 days and filters on env."
  }
  assert {
    condition     = length(datadog_security_monitoring_rule.this) == 0 && length(aws_iam_role_policy_attachment.security_audit) == 0
    error_message = "SIEM rules and CSPM are off by default."
  }
  assert {
    condition     = strcontains(datadog_monitor.dbt_job_failed.query, "kube_namespace:test-data")
    error_message = "The dbt monitor watches the data namespace."
  }
}

run "siem_rules" {
  command = plan
  variables {
    cloud_siem = true
  }
  assert {
    condition     = sort(keys(datadog_security_monitoring_rule.this)) == ["kms_deletion", "root_usage", "trail_tamper"]
    error_message = "Three CloudTrail detections when Cloud SIEM is selected."
  }
}

run "rejects_inverted_thresholds" {
  command = plan
  variables {
    service = { name = "test-sample-api", error_ratio_warn = 0.1, error_ratio_crit = 0.05 }
  }
  expect_failures = [var.service]
}
