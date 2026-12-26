# Offline plan of the isolated copies with synthetic values and a mock provider.
mock_provider "aws" {}

variables {
  scope           = { project = "project", environment = "prod", partition = "aws", account_id = "000000000000", region = "ca-central-1" }
  main_vault_name = "project-prod-backup-vault"
  backup_role_arn = "arn:aws:iam::000000000000:role/project-prod-role-backup"
  lock            = { minimum_days = 14, maximum_days = 400 }
  isolated = {
    minimum_days = 35
    maximum_days = 90
    resources    = { database = { arn = "arn:aws:rds:ca-central-1:000000000000:cluster:project-prod-aurora", type = "Aurora" } }
  }
  region_settings = { mode = "existing", opt_in = { Aurora = true }, readback = { Aurora = true, DynamoDB = false } }
}

run "reversible_lock_and_isolated_copy" {
  command = plan
  assert {
    condition     = aws_backup_vault_lock_configuration.main.changeable_for_days == null && output.isolation.main_vault_lock == "GOVERNANCE"
    error_message = "The irreversible mode needs its own Owner decision and is no input here."
  }
  assert {
    condition     = one(one(aws_backup_plan.isolated.rule).copy_action).lifecycle[0].delete_after == 35 && length(aws_backup_region_settings.this) == 0
    error_message = "The copy keeps its own retention, and shared settings are only compared."
  }
}

run "unsupported_type_is_refused" {
  command = plan
  variables {
    isolated = {
      minimum_days = 35
      maximum_days = 90
      resources    = { warehouse = { arn = "arn:aws:redshift-serverless:ca-central-1:000000000000:namespace/x", type = "Redshift Serverless" } }
    }
  }
  expect_failures = [var.isolated]
}

run "shared_settings_need_a_decision" {
  command = plan
  variables {
    region_settings = { mode = "create", opt_in = { Aurora = true } }
  }
  expect_failures = [var.region_settings]
}

run "switched_off_type_is_found" {
  command = plan
  variables {
    region_settings = { mode = "existing", opt_in = { DynamoDB = true }, readback = { Aurora = true, DynamoDB = false } }
  }
  expect_failures = [var.region_settings]
}
