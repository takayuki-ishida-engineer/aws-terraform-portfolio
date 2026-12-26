output "cluster" {
  description = "Connection and ownership facts. The bootstrap secret appears only as a reference for its one reader."
  value = {
    arn                  = aws_rds_cluster.this.arn
    identifier           = local.id
    resource_id          = aws_rds_cluster.this.cluster_resource_id
    endpoint             = aws_rds_cluster.this.endpoint
    reader_endpoint      = aws_rds_cluster.this.reader_endpoint
    port                 = 5432
    database_name        = var.database_name
    tls_mode             = "verify-full"
    bootstrap_secret_arn = try(aws_rds_cluster.this.master_user_secret[0].secret_arn, null)
    backup               = var.backup
    log_group_name       = aws_cloudwatch_log_group.postgresql.name
    monitoring_role_arn  = "arn:aws:iam::${var.scope.account_id}:role/${local.prefix}-role-rds-monitoring"
  }
}
