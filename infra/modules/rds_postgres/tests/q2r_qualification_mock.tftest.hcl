mock_provider "aws" {}

variables {
  scope = { project = "fixture", environment = "dev", partition = "aws", account_id = "000000000000", region = "ca-central-1" }
}

run "fixed_positive" {
  command = plan
  variables {
    configuration = { identifier = "fixture-dev-db", engine_version = "16.6", instance_class = "db.t4g.micro", username = "fixture_admin", allocated_storage = 20, subnet_group = "fixture-private-db", security_group_ids = ["sg-00000000"], storage_key_arn = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000001", secret_key_arn = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000002", final_snapshot_identifier = "fixture-dev-db-final", multi_az = false, backup_mode = "native", engine = "rds" }
  }
  assert {
    condition     = length(aws_rds_cluster.aurora) == 0 && length(aws_rds_cluster_instance.aurora) == 0 && !aws_db_instance.this["candidate"].publicly_accessible && aws_db_instance.this["candidate"].storage_encrypted && aws_db_instance.this["candidate"].manage_master_user_password && aws_db_instance.this["candidate"].iam_database_authentication_enabled && aws_db_instance.this["candidate"].deletion_protection && !aws_db_instance.this["candidate"].skip_final_snapshot && aws_db_instance.this["candidate"].backup_retention_period == 7
    error_message = "The scoped configuration must produce only its approved synthetic plan boundary."
  }
}

run "unqualified_binding_refused" {
  command = plan
  variables {
    configuration = { identifier = "fixture-dev-db", engine_version = "16.6", instance_class = "db.t4g.micro", username = "fixture_admin", allocated_storage = 20, subnet_group = "fixture-private-db", security_group_ids = ["sg-00000000"], storage_key_arn = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000001", secret_key_arn = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000002", final_snapshot_identifier = "fixture-dev-db-final", multi_az = false, backup_mode = "aws_backup", engine = "rds" }
  }
  expect_failures = [var.configuration]
}
