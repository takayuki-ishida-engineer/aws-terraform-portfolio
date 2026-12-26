# gate main.tf.json var.prepared_configuration == null
# Offline plan behind the gate. The repository keeps the gate closed.
mock_provider "aws" {}

variables {
  scope                  = { project = "project-b", environment = "prod", partition = "aws", account_id = "222222222222", region = "ca-central-1" }
  prepared_configuration = { key_arn = "arn:aws:kms:ca-central-1:222222222222:key/00000000-0000-0000-0000-000000000001", approved_pitr_days = 35 }
}

run "records_are_protected" {
  command = plan
  assert {
    condition     = length(aws_dynamodb_table.ops) == 4 && alltrue([for t in aws_dynamodb_table.ops : t.deletion_protection_enabled && t.point_in_time_recovery[0].enabled && t.server_side_encryption[0].kms_key_arn == var.prepared_configuration.key_arn])
    error_message = "All four operations tables are encrypted, recoverable and protected from deletion."
  }
}
