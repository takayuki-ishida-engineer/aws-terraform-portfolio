mock_provider "aws" {}

variables {
  scope = { project = "fixture", environment = "dev", partition = "aws", account_id = "000000000000", region = "ca-central-1" }
}

run "residual_positive" {
  command = plan
  variables {
    configuration = { name = "fixture-dev-audit-trail", bucket_name = "fixture-dev-audit", bucket_kms_arn = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000001", recorder_role_arn = "", config_channel_bucket = "" }
  }
  assert {
    condition     = length(aws_cloudtrail.this) == 1 && !aws_cloudtrail.this["candidate"].enable_logging && aws_cloudtrail.this["candidate"].enable_log_file_validation && aws_cloudtrail.this["candidate"].kms_key_id == var.configuration.bucket_kms_arn && length(aws_config_configuration_recorder.this) == 0 && length(aws_config_delivery_channel.this) == 0 && length(aws_config_configuration_recorder_status.this) == 0
    error_message = "The fixture must stay inside the registered synthetic resource boundary."
  }
}

run "residual_unqualified_input_rejected" {
  command = plan
  variables {
    configuration = { name = "fixture-dev-audit-trail", bucket_name = "fixture-dev-audit", bucket_kms_arn = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000001", recorder_role_arn = "arn:aws:iam::000000000000:role/unreviewed-config", config_channel_bucket = "" }
  }
  expect_failures = [var.configuration]
}
