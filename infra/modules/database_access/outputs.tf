output "db_subnet_group_name" {
  description = "Input for rds_postgres configuration.subnet_group."
  value       = aws_db_subnet_group.this.name
}

output "security_group_id" {
  description = "Input for rds_postgres configuration.security_group_ids."
  value       = aws_security_group.database.id
}

output "parameter_group_name" {
  description = "DB parameter group (rds_postgresql) or cluster parameter group (aurora_postgresql) with rds.force_ssl=1. rds_postgres does not yet accept it; wiring is an open item."
  value       = local.is_aurora ? aws_rds_cluster_parameter_group.aurora[0].name : aws_db_parameter_group.rds[0].name
}

output "client_tls_contract" {
  description = "Client-side contract: server TLS is enforced by the parameter group; clients must verify the RDS CA bundle and the endpoint hostname (sslmode=verify-full)."
  value       = { port = 5432, server_tls_required = true, client_sslmode = "verify-full", ca_source = "AWS RDS regional CA bundle" }
}
