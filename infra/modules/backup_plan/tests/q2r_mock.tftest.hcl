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
    configuration = { name = "fixture-dev-backup", key_arn = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000000", approved_periodic_retention_days = 30, selection_role_arn = "arn:aws:iam::000000000000:role/fixture-backup", periodic_source_arns = ["arn:aws:rds:ca-central-1:000000000000:db:fixture"] }
  }
  assert {
    condition = (
      length(aws_backup_plan.this) == 1 && length(aws_backup_vault.this) == 1 &&
      !one(aws_backup_plan.this["candidate"].rule).enable_continuous_backup &&
      one(aws_backup_plan.this["candidate"].rule).lifecycle[0].delete_after == 30 &&
      !aws_backup_vault.this["candidate"].force_destroy &&
      length(aws_backup_restore_testing_plan.this) == 0 &&
      length(aws_backup_vault_lock_configuration.this) == 0 &&
      length(aws_backup_logically_air_gapped_vault.this) == 0
    )
    error_message = "Require periodic-only backup, protected vault and explicit advanced feature selection."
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
    configuration = { name = "fixture-dev-backup", key_arn = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000000", approved_periodic_retention_days = 30, selection_role_arn = "arn:aws:iam::000000000000:role/fixture-backup", periodic_source_arns = ["arn:aws:rds:ca-central-1:000000000000:db:fixture"] }
  }
  expect_failures = [var.configuration]
}

run "vault_lock_outside_periodic_slice_refused" {
  command = plan
  variables {
    configuration = {
      name                             = "fixture-dev-backup"
      key_arn                          = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000000"
      approved_periodic_retention_days = 30
      selection_role_arn               = "arn:aws:iam::000000000000:role/fixture-backup"
      periodic_source_arns             = ["arn:aws:rds:ca-central-1:000000000000:db:fixture"]
      lock                             = { min_days = 10, max_days = 90 }
    }
  }
  expect_failures = [var.configuration]
}
