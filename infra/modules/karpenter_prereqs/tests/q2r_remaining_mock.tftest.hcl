mock_provider "aws" {}

variables {
  scope = { project = "fixture", environment = "dev", partition = "aws", region = "ca-central-1", account_id = "000000000000" }
}

run "disabled_inventory" {
  command = plan
  assert {
    condition     = length(aws_sqs_queue.this) == 0 && length(aws_iam_role.this) == 0 && length(aws_iam_instance_profile.node) == 0
    error_message = "Unexpected draft resource inventory or contract."
  }
}
