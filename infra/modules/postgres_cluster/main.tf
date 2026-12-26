# Aurora PostgreSQL of the PROD workload. The fixture-only rds_postgres module stays
# unchanged. Changing the engine is a migration with its own design, never an input here.
#
# Credentials: RDS creates and rotates the bootstrap secret with the security key. Only the
# bootstrap procedure reads it (data/postgres-bootstrap). Applications use IAM database
# authentication or a Vault role, never this secret.
#
# Backups: exactly one owner of the point-in-time window. With owner database the cluster
# keeps it. With owner aws_backup the plan of the backup root sets the same number of days,
# so retention_days must equal its delete_after_days. Snapshots of the plan are separate.
#
# Diagnosis: slow statements and locks in the exported log, Performance Insights with the
# data key, enhanced monitoring with its own role. Statement text can hold data, therefore
# the log group uses the logs key and nobody but operators reads it.
#
# Cost factors: two instances, Performance Insights longer than 7 days, advanced Database
# Insights, log volume.
#
# Evidence: Aurora User Guide "Using SSL/TLS", "IAM database authentication", "Password
# management with AWS Secrets Manager", "Enhanced Monitoring"; AWS Backup Developer Guide
# "Continuous backups and point-in-time restore".

locals {
  prefix = "${var.scope.project}-${var.scope.environment}"
  id     = "${local.prefix}-aurora"
  arn    = "arn:aws:rds:${var.scope.region}:${var.scope.account_id}"
  major  = split(".", var.engine_version)[0]
  parameters = {
    "rds.force_ssl"              = { value = "1", method = "immediate" }
    "password_encryption"        = { value = "scram-sha-256", method = "immediate" }
    "shared_preload_libraries"   = { value = "pg_stat_statements,pgaudit", method = "pending-reboot" }
    "pgaudit.log"                = { value = "ddl,role", method = "pending-reboot" }
    "log_connections"            = { value = "1", method = "immediate" }
    "log_disconnections"         = { value = "1", method = "immediate" }
    "log_lock_waits"             = { value = "1", method = "immediate" }
    "log_min_duration_statement" = { value = tostring(var.diagnosis.slow_statement_ms), method = "immediate" }
  }
}

resource "aws_rds_cluster_parameter_group" "this" {
  name        = "${local.prefix}-pg-aurora${local.major}"
  family      = "aurora-postgresql${local.major}"
  description = "TLS only, audit of roles and definitions, slow statements."
  dynamic "parameter" {
    for_each = local.parameters
    content {
      name         = parameter.key
      value        = parameter.value.value
      apply_method = parameter.value.method
    }
  }
  tags = { Name = "${local.prefix}-pg-aurora${local.major}", service = "rds" }

  lifecycle {
    create_before_destroy = true
  }
}

resource "aws_cloudwatch_log_group" "postgresql" {
  name              = "/aws/rds/cluster/${local.id}/postgresql"
  retention_in_days = var.diagnosis.log_retention_days
  kms_key_id        = var.keys.logs
  tags              = { Name = "/aws/rds/cluster/${local.id}/postgresql", service = "logs" }
}

resource "aws_iam_role" "monitoring" {
  name                 = "${local.prefix}-role-rds-monitoring"
  max_session_duration = 3600
  permissions_boundary = var.permissions_boundary_arn
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect    = "Allow"
      Action    = "sts:AssumeRole"
      Principal = { Service = "monitoring.rds.amazonaws.com" }
      Condition = { StringEquals = { "aws:SourceAccount" = var.scope.account_id }, ArnLike = { "aws:SourceArn" = "${local.arn}:db:${local.id}-*" } }
    }]
  })
  tags = { Name = "${local.prefix}-role-rds-monitoring", service = "role" }
}

resource "aws_iam_role_policy_attachment" "monitoring" {
  role       = aws_iam_role.monitoring.name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AmazonRDSEnhancedMonitoringRole"
}

resource "aws_rds_cluster" "this" {
  cluster_identifier                    = local.id
  engine                                = "aurora-postgresql"
  engine_version                        = var.engine_version
  database_name                         = var.database_name
  master_username                       = "bootstrap"
  manage_master_user_password           = true
  master_user_secret_kms_key_id         = var.keys.secret
  iam_database_authentication_enabled   = true
  storage_encrypted                     = true
  kms_key_id                            = var.keys.data
  db_subnet_group_name                  = var.network.subnet_group_name
  vpc_security_group_ids                = [var.network.security_group_id]
  port                                  = 5432
  db_cluster_parameter_group_name       = aws_rds_cluster_parameter_group.this.name
  backup_retention_period               = var.backup.retention_days
  preferred_backup_window               = "04:00-05:00"
  preferred_maintenance_window          = "sun:05:30-sun:06:30"
  copy_tags_to_snapshot                 = true
  deletion_protection                   = true
  skip_final_snapshot                   = false
  final_snapshot_identifier             = "${local.id}-final"
  apply_immediately                     = false
  allow_major_version_upgrade           = false
  enabled_cloudwatch_logs_exports       = ["postgresql"]
  performance_insights_enabled          = true
  performance_insights_kms_key_id       = var.keys.data
  performance_insights_retention_period = var.diagnosis.insights_days
  database_insights_mode                = var.diagnosis.insights_days >= 465 ? "advanced" : "standard"
  tags                                  = { Name = local.id, service = "rds", backup = var.backup.owner == "aws_backup" ? "continuous" : "standard" }

  lifecycle {
    prevent_destroy = true
    # RDS applies minor versions of the engine in the maintenance window.
    ignore_changes = [engine_version]
  }
  depends_on = [aws_cloudwatch_log_group.postgresql]
}

resource "aws_rds_cluster_instance" "this" {
  for_each                     = var.instances
  identifier                   = "${local.id}-${each.key}"
  cluster_identifier           = aws_rds_cluster.this.id
  engine                       = "aurora-postgresql"
  instance_class               = each.value.instance_class
  availability_zone            = each.value.availability_zone
  promotion_tier               = each.value.promotion_tier
  publicly_accessible          = false
  auto_minor_version_upgrade   = false
  ca_cert_identifier           = "rds-ca-rsa2048-g1"
  monitoring_interval          = 60
  monitoring_role_arn          = aws_iam_role.monitoring.arn
  performance_insights_enabled = true
  tags                         = { Name = "${local.id}-${each.key}", service = "rds" }

  lifecycle {
    prevent_destroy = true
  }
}
