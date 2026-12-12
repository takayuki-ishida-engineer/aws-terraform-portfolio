output "database_subnet_ids" {
  description = "Database subnet ID by key (input database_access.database_subnet_ids)."
  value       = { for key, subnet in aws_subnet.this : key => subnet.id }
}

output "database_subnet_azs" {
  description = "Availability Zone by key (input database_access.database_subnet_azs)."
  value       = { for key, subnet in aws_subnet.this : key => subnet.availability_zone }
}

output "route_table_id" {
  description = "Database route table (local route only)."
  value       = aws_route_table.this.id
}
