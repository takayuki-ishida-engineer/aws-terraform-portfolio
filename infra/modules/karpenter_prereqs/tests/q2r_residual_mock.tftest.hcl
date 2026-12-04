mock_provider "aws" {}

variables {
  scope = { project = "fixture", environment = "dev", partition = "aws", account_id = "000000000000", region = "ca-central-1" }
}

run "residual_positive" {
  command = plan
  variables {
    configuration = { queue_name = "fixture-dev-karpenter", role_name = "", exact_controller_trust_json = "", queue_key_arn = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000001" }
  }
  assert {
    condition     = length(aws_sqs_queue.this) == 1 && aws_sqs_queue.this["candidate"].kms_master_key_id == var.configuration.queue_key_arn && aws_sqs_queue.this["candidate"].message_retention_seconds == 300 && length(aws_iam_role.this) == 0 && length(aws_iam_instance_profile.node) == 0
    error_message = "The fixture must stay inside the registered synthetic resource boundary."
  }
}

run "residual_unqualified_input_rejected" {
  command = plan
  variables {
    configuration = { queue_name = "fixture-dev-karpenter", role_name = "", exact_controller_trust_json = "{}", queue_key_arn = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000001" }
  }
  expect_failures = [var.configuration]
}
