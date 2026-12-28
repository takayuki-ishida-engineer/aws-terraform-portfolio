# Mock-provider plans (written in pass 8, not run).
mock_provider "aws" {
  mock_data "aws_iam_policy_document" {
    defaults = { json = "{\"Version\":\"2012-10-17\",\"Statement\":[]}" }
  }
}

# The repository body contains this role ARN. Without a planned value the body stays unknown.
override_resource {
  target          = aws_iam_role.search_snapshot
  override_during = plan
  values          = { arn = "arn:aws:iam::000000000000:role/test-stg-role-search-snapshot" }
}

variables {
  expected_scope    = { environment = "stg", partition = "aws", region = "ca-central-1", account_id = "000000000000" }
  name_prefix       = "test-stg"
  vault_kms_key_arn = "arn:aws:kms:ca-central-1:000000000000:key/11111111-2222-3333-4444-555555555555"
  topic_kms_key_arn = "arn:aws:kms:ca-central-1:000000000000:key/66666666-7777-8888-9999-000000000000"
  plans = {
    standard = {
      rules = { daily = { schedule = "cron(0 5 ? * * *)", delete_after_days = 14 } }
    }
    pitr = {
      rules         = { continuous = { schedule = "cron(0 5 ? * * *)", delete_after_days = 14, continuous_backup = true } }
      resource_arns = ["arn:aws:s3:::test-stg-s3-tfstate"]
      select_by_tag = false
    }
  }
}

run "plans_vault_selections_and_alerts" {
  command = plan

  assert {
    condition     = aws_backup_vault.this.name == "test-stg-backup-vault" && aws_backup_vault.this.force_destroy == false
    error_message = "The vault follows the naming convention and is never force-destroyed."
  }
  assert {
    condition     = length(aws_backup_vault_policy.this) == 1
    error_message = "Recovery points are protected by default."
  }
  assert {
    condition     = aws_backup_plan.this["standard"].name == "test-stg-backup-plan-standard" && length(aws_backup_plan.this) == 2
    error_message = "One plan per tier."
  }
  assert {
    condition     = aws_backup_selection.this["standard"].resources == toset(["*"]) && length(aws_backup_selection.this["standard"].condition) == 1
    error_message = "Tag-based tiers select by the backup and env tags."
  }
  assert {
    condition     = aws_backup_selection.this["pitr"].resources == toset(["arn:aws:s3:::test-stg-s3-tfstate"]) && length(aws_backup_selection.this["pitr"].condition) == 0
    error_message = "Explicit tiers select only their ARNs."
  }
  assert {
    condition     = length(aws_iam_role_policy_attachment.backup) == 4
    error_message = "The service role carries the backup, restore and S3 managed policies."
  }
  assert {
    condition     = strcontains(aws_cloudwatch_event_rule.failures.event_pattern, "Backup Job State Change") && strcontains(aws_cloudwatch_event_rule.failures.event_pattern, "FAILED")
    error_message = "Failed jobs are routed to the alert topic."
  }
  assert {
    condition     = length(aws_backup_vault_lock_configuration.this) == 0 && length(aws_backup_restore_testing_plan.this) == 0 && length(aws_backup_framework.this) == 0 && length(aws_iam_role.search_snapshot) == 0
    error_message = "Optional features stay off by default."
  }
}

run "dev_without_protection_policy" {
  command = plan
  variables {
    expected_scope          = { environment = "dev", partition = "aws", region = "ca-central-1", account_id = "000000000000" }
    name_prefix             = "test-dev"
    protect_recovery_points = false
    plans                   = { standard = { rules = { daily = { schedule = "cron(0 5 ? * * *)", delete_after_days = 7 } } } }
  }
  assert {
    condition     = length(aws_backup_vault_policy.this) == 0
    error_message = "DEV can leave recovery point deletion open for cleanup."
  }
}

run "optional_features" {
  command = plan
  variables {
    vault_lock      = { min_retention_days = 7, max_retention_days = 400 }
    audit_framework = { minimum_retention_days = 14 }
    restore_testing = {
      schedule   = "cron(0 9 ? * SAT *)"
      selections = { rds = { protected_resource_type = "RDS", tier = "standard" } }
    }
    search_snapshot_repository = { bucket_arn = "arn:aws:s3:::test-stg-s3-snapshots" }
  }
  assert {
    condition     = output.vault_lock_mode == "governance"
    error_message = "A lock without changeable_for_days is governance mode."
  }
  assert {
    condition     = aws_backup_restore_testing_plan.this[0].name == "test_stg_backup_restore" && aws_backup_restore_testing_selection.this["rds"].protected_resource_type == "RDS"
    error_message = "Restore testing uses underscore names and the selected type."
  }
  assert {
    condition     = length(distinct([for c in aws_backup_framework.this[0].control : c.name])) == 6
    error_message = "The audit framework carries six controls."
  }
  assert {
    condition     = jsondecode(output.search_snapshot.repository_body).settings.bucket == "test-stg-s3-snapshots"
    error_message = "The snapshot repository body names the bucket."
  }
}

run "rejects_long_continuous_retention" {
  command = plan
  variables {
    plans = { pitr = { rules = { continuous = { schedule = "cron(0 5 ? * * *)", delete_after_days = 60, continuous_backup = true } } } }
  }
  expect_failures = [var.plans]
}

run "rejects_wildcard_resource_arn" {
  command = plan
  variables {
    plans = { standard = { rules = { daily = { schedule = "cron(0 5 ? * * *)", delete_after_days = 7 } }, resource_arns = ["arn:aws:s3:::*"] } }
  }
  expect_failures = [var.plans]
}

run "rejects_unknown_restore_tier" {
  command = plan
  variables {
    restore_testing = {
      schedule   = "cron(0 9 ? * SAT *)"
      selections = { rds = { protected_resource_type = "RDS", tier = "gold" } }
    }
  }
  expect_failures = [var.restore_testing]
}

# Pass 11: Redshift (Serverless in this portfolio) is excluded from restore testing;
# runbook R13 of the PROD operations documentation covers it manually.
run "rejects_redshift_restore_testing" {
  command = plan
  variables {
    restore_testing = {
      schedule   = "cron(0 9 ? * SAT *)"
      selections = { redshift = { protected_resource_type = "Redshift", tier = "standard" } }
    }
  }
  expect_failures = [var.restore_testing]
}
