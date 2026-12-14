output "db_subnet_group_name" {
  description = "Input for rds_postgres configuration.subnet_group."
  value       = aws_db_subnet_group.this.name
}

output "security_group_id" {
  description = "Input for rds_postgres configuration.security_group_ids."
  value       = aws_security_group.database.id
}

output "parameter_group_name" {
  description = "DB parameter group (rds_postgresql) or cluster parameter group (aurora_postgresql) with rds.force_ssl=1. Passed to rds_postgres configuration.parameter_group_name."
  value       = local.is_aurora ? aws_rds_cluster_parameter_group.aurora[0].name : aws_db_parameter_group.rds[0].name
}

output "client_tls_contract" {
  description = "Client-side contract: server TLS is enforced by the parameter group; clients must verify the RDS CA bundle and the endpoint hostname (sslmode=verify-full)."
  value       = { port = 5432, server_tls_required = true, client_sslmode = "verify-full", ca_source = "AWS RDS regional CA bundle" }
}

output "boundary_reference" {
  value = {
    vpc_id                             = var.vpc_id
    engine                             = var.engine
    db_subnet_group_name               = aws_db_subnet_group.this.name
    security_group_id                  = aws_security_group.database.id
    parameter_group_name               = local.is_aurora ? aws_rds_cluster_parameter_group.aurora[0].name : aws_db_parameter_group.rds[0].name
    approved_source_security_group_ids = var.approved_source_security_group_ids
    database_subnet_ids                = var.database_subnet_ids
    database_subnet_azs                = var.database_subnet_azs
    client_tls_contract = {
      port                = 5432
      server_tls_required = true
      client_sslmode      = "verify-full"
      ca_source           = "AWS RDS regional CA bundle"
    }
  }

  depends_on = [aws_vpc_security_group_ingress_rule.postgres]
}
