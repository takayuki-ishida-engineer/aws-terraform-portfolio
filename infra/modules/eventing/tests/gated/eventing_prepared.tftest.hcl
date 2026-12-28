# gate main.tf.json var.prepared_configuration == null
# Offline plan behind the gate. The repository keeps the gate closed.
mock_provider "aws" {}

variables {
  scope = { project = "project-b", environment = "prod", partition = "aws", account_id = "222222222222", region = "ca-central-1" }
  prepared_configuration = {
    name           = "project-b-prod-eventbus-ops"
    key_arn        = "arn:aws:kms:ca-central-1:222222222222:key/00000000-0000-0000-0000-000000000001"
    retention_days = 30
    sources        = ["aws.cloudwatch", "portfolio.operations"]
    pipe           = { role_arn = "arn:aws:iam::222222222222:role/project-b-prod-role-pipe", source_arn = "arn:aws:sqs:ca-central-1:222222222222:project-b-prod-sqs-signals" }
  }
}

run "bus_keeps_and_encrypts_events" {
  command = plan
  assert {
    condition     = aws_cloudwatch_event_bus.this["candidate"].kms_key_identifier == var.prepared_configuration.key_arn && aws_cloudwatch_event_archive.this["candidate"].retention_days == 30 && aws_pipes_pipe.operations["candidate"].desired_state == "STOPPED"
    error_message = "The operations bus is encrypted, keeps its events and starts no pipe."
  }
}
