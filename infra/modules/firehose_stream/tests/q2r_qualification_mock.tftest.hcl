mock_provider "aws" {}

variables {
  scope = { project = "fixture", environment = "dev", partition = "aws", account_id = "000000000000", region = "ca-central-1" }
}

run "fixed_positive" {
  command = plan
  variables {
    configuration = { name = "fixture-dev-firehose", bucket_arn = "arn:aws:s3:::fixture-data-sink", role_arn = "arn:aws:iam::000000000000:role/fixture-owned", key_arn = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000001" }
  }
  assert {
    condition     = aws_kinesis_firehose_delivery_stream.this["candidate"].destination == "extended_s3" && aws_kinesis_firehose_delivery_stream.this["candidate"].extended_s3_configuration[0].kms_key_arn == var.configuration.key_arn && aws_kinesis_firehose_delivery_stream.this["candidate"].extended_s3_configuration[0].compression_format == "GZIP"
    error_message = "The scoped configuration must produce only its approved synthetic plan boundary."
  }
}

run "unqualified_binding_refused" {
  command = plan
  variables {
    configuration = { name = "fixture-dev-firehose", bucket_arn = "arn:aws:s3:::external-sink", role_arn = "arn:aws:iam::000000000000:role/fixture-owned", key_arn = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000001" }
  }
  expect_failures = [var.configuration]
}
