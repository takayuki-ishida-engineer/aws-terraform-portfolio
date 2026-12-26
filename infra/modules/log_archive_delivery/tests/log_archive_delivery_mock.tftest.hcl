# Offline plan of the log archive with synthetic values and a mock provider.
mock_provider "aws" {}

variables {
  scope                    = { project = "project", environment = "prod", partition = "aws", account_id = "000000000000", region = "ca-central-1" }
  log_groups               = { api = "/project/prod/api" }
  archive                  = { bucket_name = "project-prod-s3-data-raw", key_arn = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000002" }
  logs_key_arn             = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000001"
  permissions_boundary_arn = "arn:aws:iam::000000000000:policy/project-prod-policy-boundary-service"
  topic_arn                = "arn:aws:sns:ca-central-1:000000000000:project-prod-sns-operations"
}

run "records_keep_their_origin" {
  command = plan
  assert {
    condition     = one(aws_kinesis_firehose_delivery_stream.logs.extended_s3_configuration).compression_format == "UNCOMPRESSED" && length(one(aws_kinesis_firehose_delivery_stream.logs.extended_s3_configuration).processing_configuration) == 0
    error_message = "The gzip record with its envelope is stored unchanged."
  }
  assert {
    condition     = length(output.archive.subscriptions) == 0 && one(aws_kinesis_firehose_delivery_stream.logs.server_side_encryption).key_type == "CUSTOMER_MANAGED_CMK"
    error_message = "No log group sends before the activation, and the stream is encrypted."
  }
}

run "enabled_groups_send" {
  command = plan
  variables {
    enabled = true
  }
  assert {
    condition     = join(",", output.archive.subscriptions) == "/project/prod/api"
    error_message = "Only the named groups send."
  }
}

run "own_delivery_log_is_refused" {
  command = plan
  variables {
    log_groups = { loop = "/aws/kinesisfirehose/project-prod-firehose-logs-raw" }
  }
  expect_failures = [var.log_groups]
}

run "log_functions_are_refused" {
  command = plan
  variables {
    log_groups = { loop = "/aws/lambda/project-prod-lambda-log-queries" }
  }
  expect_failures = [var.log_groups]
}

run "other_bucket_is_refused" {
  command = plan
  variables {
    archive = { bucket_name = "project-prod-s3-audit", key_arn = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000002" }
  }
  expect_failures = [var.archive]
}
