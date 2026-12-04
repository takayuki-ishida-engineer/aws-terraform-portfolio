mock_provider "aws" {}

variables {
  scope = {
    project     = "fixture"
    environment = "dev"
    partition   = "aws"
    region      = "ca-central-1"
    account_id  = "000000000000"
  }
}

run "synthetic_contract" {
  command = plan
  variables {
    configuration = { key_arns = { for k in ["ops-findings", "ops-operations", "ops-analysis", "ops-idempotency"] : k => "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000000" }, approved_pitr_days = 7 }
  }
  assert {
    condition = (
      length(aws_dynamodb_table.ops) == 4 && alltrue([for k, t in aws_dynamodb_table.ops :
        t.hash_key == "PK" && t.deletion_protection_enabled &&
        t.point_in_time_recovery[0].enabled && !try(t.ttl[0].enabled, false)
      ]) && aws_dynamodb_table.ops["ops-idempotency"].range_key == null
    )
    error_message = "Expected exact four tables, PITR and no TTL; idempotency has only its original PK."
  }
}

run "non_synthetic_scope_refused" {
  command = plan
  variables {
    scope = {
      project     = "fixture"
      environment = "dev"
      partition   = "aws"
      region      = "ca-central-1"
      account_id  = "111111111111"
    }
    configuration = { key_arns = { for k in ["ops-findings", "ops-operations", "ops-analysis", "ops-idempotency"] : k => "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000000" }, approved_pitr_days = 7 }
  }
  expect_failures = [var.configuration]
}
