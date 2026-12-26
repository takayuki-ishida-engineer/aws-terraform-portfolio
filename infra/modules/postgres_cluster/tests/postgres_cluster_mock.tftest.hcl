# Offline plan of the database with synthetic values and a mock provider.
mock_provider "aws" {}

variables {
  scope          = { project = "project", environment = "prod", partition = "aws", account_id = "000000000000", region = "ca-central-1" }
  engine_version = "16.6"
  database_name  = "orders"
  keys = {
    data   = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000002"
    secret = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000004"
    logs   = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000001"
  }
  network = { subnet_group_name = "project-prod-database", security_group_id = "sg-0123456789abcdef0" }
  instances = {
    a = { instance_class = "db.r7g.large", availability_zone = "ca-central-1a", promotion_tier = 0 }
    b = { instance_class = "db.r7g.large", availability_zone = "ca-central-1b", promotion_tier = 1 }
  }
  backup                   = { owner = "database", retention_days = 35 }
  permissions_boundary_arn = "arn:aws:iam::000000000000:policy/project-prod-policy-boundary-service"
}

run "private_encrypted_and_observable" {
  command = plan
  assert {
    condition     = aws_rds_cluster.this.storage_encrypted && aws_rds_cluster.this.manage_master_user_password && aws_rds_cluster.this.iam_database_authentication_enabled && alltrue([for i in aws_rds_cluster_instance.this : !i.publicly_accessible && i.monitoring_interval == 60])
    error_message = "Encryption, managed secret, IAM authentication, private instances and monitoring are fixed."
  }
  assert {
    condition     = one([for p in aws_rds_cluster_parameter_group.this.parameter : p.value if p.name == "rds.force_ssl"]) == "1" && one([for p in aws_rds_cluster_parameter_group.this.parameter : p.value if p.name == "log_min_duration_statement"]) == "1000"
    error_message = "Connections need TLS, and slow statements are logged."
  }
  assert {
    condition     = aws_rds_cluster.this.database_insights_mode == "standard" && aws_rds_cluster.this.tags["backup"] == "standard" && aws_rds_cluster.this.backup_retention_period == 35
    error_message = "The database owns its point-in-time window."
  }
}

run "aws_backup_can_own_the_window" {
  command = plan
  variables {
    backup    = { owner = "aws_backup", retention_days = 35 }
    diagnosis = { insights_days = 465 }
  }
  assert {
    condition     = aws_rds_cluster.this.tags["backup"] == "continuous" && aws_rds_cluster.this.database_insights_mode == "advanced"
    error_message = "The tag selects the continuous rule of the backup root."
  }
}

run "one_zone_is_refused" {
  command = plan
  variables {
    instances = { a = { instance_class = "db.r7g.large", availability_zone = "ca-central-1a", promotion_tier = 0 } }
  }
  expect_failures = [var.instances]
}

run "short_window_is_refused" {
  command = plan
  variables {
    backup = { owner = "database", retention_days = 7 }
  }
  expect_failures = [var.backup]
}

run "shared_key_is_refused" {
  command = plan
  variables {
    keys = {
      data   = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000002"
      secret = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000002"
      logs   = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000001"
    }
  }
  expect_failures = [var.keys]
}

run "undocumented_insights_period_is_refused" {
  command = plan
  variables {
    diagnosis = { insights_days = 30 }
  }
  expect_failures = [var.diagnosis]
}
