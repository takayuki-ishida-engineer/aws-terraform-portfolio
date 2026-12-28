# Pre-implementation native test candidate (pass 11, not run). Mock providers only.
mock_provider "aws" {
  mock_data "aws_iam_policy_document" {
    defaults = { json = "{\"Version\":\"2012-10-17\",\"Statement\":[]}" }
  }
}

mock_provider "newrelic" {}

variables {
  project             = "test"
  environment         = "prod"
  newrelic_account_id = "1234567"
  aws_regions         = ["ca-central-1"]
  service             = { app_name = "test-sample-api" }

  newrelic_principal_arns = ["arn:aws:iam::222222222222:root"]
  metric_stream = {
    account_id         = "111111111111"
    region             = "ca-central-1"
    newrelic_region    = "US"
    include_filters    = { "AWS/Lambda" = ["Errors"] }
    backup_bucket_arn  = "arn:aws:s3:::test-prod-s3-metric-backup"
    kms_key_arn        = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000001"
    license_secret_arn = "arn:aws:secretsmanager:ca-central-1:111111111111:secret:/test/prod/newrelic-license-AbCdEf"
  }
}

run "pull_mode_and_conditions" {
  command = plan
  assert {
    condition     = newrelic_cloud_aws_link_account.this.metric_collection_mode == "PULL" && newrelic_cloud_aws_link_account.this.name == "test-prod"
    error_message = "API polling only; no license key leaves New Relic."
  }
}

run "rejects_fast_polling_value" {
  command = plan
  variables {
    polling_interval_seconds = 10
  }
  expect_failures = [var.polling_interval_seconds]
}
