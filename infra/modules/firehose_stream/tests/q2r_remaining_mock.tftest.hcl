mock_provider "aws" {}

variables {
  scope = { project = "fixture", environment = "dev", partition = "aws", region = "ca-central-1", account_id = "000000000000" }
}

run "disabled_inventory" {
  command = plan
  assert {
    condition     = length(aws_kinesis_firehose_delivery_stream.this) == 0
    error_message = "Unexpected draft resource inventory or contract."
  }
}
