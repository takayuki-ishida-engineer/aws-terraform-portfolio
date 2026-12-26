# gate preimpl-backup-protection.tf var.backup_protection == null
# Offline plan behind the gate: periodic and continuous backups of the reviewed targets and an isolated restore test. The repository keeps every gate closed. All identifiers are dummies.
mock_provider "aws" {
  mock_data "aws_iam_policy_document" {
    defaults = { json = "{\"Version\":\"2012-10-17\",\"Statement\":[]}" }
  }
}

variables {
  scope                = { project = "project", environment = "prod", partition = "aws", account_id = "111111111111", region = "ca-central-1" }
  backup_key_reference = { keys = { logs = { key_arn = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000001", alias_name = "alias/project-prod-kms-logs" }, data = { key_arn = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000002", alias_name = "alias/project-prod-kms-data" }, ops = { key_arn = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000003", alias_name = "alias/project-prod-kms-ops" }, security = { key_arn = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000004", alias_name = "alias/project-prod-kms-security" }, backup = { key_arn = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000005", alias_name = "alias/project-prod-kms-backup" }, eks-secrets = { key_arn = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000006", alias_name = "alias/project-prod-kms-eks-secrets" } } }
  backup_alarm_reference = {
    schema_version = 1, status = "BLOCKED", activation_permitted = false, scope = { project = "project", environment = "prod", partition = "aws", account_id = "111111111111", region = "ca-central-1" }
    topic_arn      = "arn:aws:sns:ca-central-1:111111111111:project-prod-sns-operations", topic_kms_key_arn = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000003"
  }
  backup_database_reference = {
    schema_version = 1, status = "BLOCKED", activation_permitted = false, scope = { project = "project", environment = "prod", partition = "aws", account_id = "111111111111", region = "ca-central-1" }
    backup_target  = { resource_arn = "arn:aws:rds:ca-central-1:111111111111:cluster:project-prod-aurora", backup_mode = "native" }
  }
  backup_storage_reference = {
    schema_version        = 1, status = "BLOCKED", scope = { project = "project", environment = "prod", partition = "aws", account_id = "111111111111", region = "ca-central-1" }
    kms_domain_by_purpose = { app-data = "data" }
    buckets               = { app-data = { bucket_name = "project-prod-s3-app-data", bucket_arn = "arn:aws:s3:::project-prod-s3-app-data" } }
  }
  backup_backend_reference = {
    bucket_name = "project-prod-s3-tfstate", expected_bucket_owner = "111111111111", key = "project/prod/ca-central-1/backup/terraform.tfstate", region = "ca-central-1", use_lockfile = true
  }
  backup_restore_isolation_reference = {
    schema_version = 1, status = "BLOCKED", activation_permitted = false, scope = { project = "project", environment = "prod", partition = "aws", account_id = "111111111111", region = "ca-central-1" }
    profiles = {
      database = { resource_type = "Aurora", db_subnet_group_name = "project-prod-restore", isolated_vpc_id = "vpc-00000000000000009", security_group_ids = ["sg-00000000000000009"], recovery_key_arn = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000005", isolation_evidence_sha256 = "0000000000000000000000000000000000000000000000000000000000000000" }
    }
  }
  backup_protection = {
    vault_kms_key_arn = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000005"
    topic_kms_key_arn = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000003"
    state_bucket_arn  = "arn:aws:s3:::project-prod-s3-tfstate"
    alarm_topic_arn   = "arn:aws:sns:ca-central-1:111111111111:project-prod-sns-operations"
    selection         = { database = true, storage_purposes = ["app-data"], state_continuous = true }
    restore_testing = {
      schedule   = "cron(0 6 ? * SUN *)"
      selections = { aurora = { protected_resource_type = "Aurora", tier = "standard", resource_keys = ["database"], restore_profile_key = "database" } }
    }
  }
}

run "every_target_has_one_plan" {
  command = plan
  assert {
    condition     = jsonencode(sort(keys(output.backup_protection["env"].plan_ids))) == jsonencode(["pitr", "standard"]) && output.backup_protection["env"].vault_lock_mode == null
    error_message = "The database and the storage belong to the periodic plan, the State bucket to the continuous plan, and no lock is made."
  }
  assert {
    condition     = jsonencode(module.backup_protection["env"].selection_details_candidate["standard"].resource_arns) == jsonencode(["arn:aws:rds:ca-central-1:111111111111:cluster:project-prod-aurora", "arn:aws:s3:::project-prod-s3-app-data"])
    error_message = "Only the reviewed targets are selected."
  }
}

run "another_alarm_route_is_refused" {
  command = plan
  variables {
    backup_alarm_reference = {
      schema_version = 1, status = "BLOCKED", activation_permitted = false, scope = { project = "project", environment = "prod", partition = "aws", account_id = "111111111111", region = "ca-central-1" }
      topic_arn      = "arn:aws:sns:ca-central-1:111111111111:project-prod-sns-other", topic_kms_key_arn = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000003"
    }
  }
  expect_failures = [var.backup_protection]
}
