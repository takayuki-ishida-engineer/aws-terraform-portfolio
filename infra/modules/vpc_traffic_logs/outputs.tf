output "flow_log_id" {
  description = "VPC flow log ID."
  value       = aws_flow_log.this.id
}

output "query_log_group_name" {
  description = "Resolver query log group, input of the hunting rules."
  value       = module.queries.log_group_name
}

output "query_log_config_id" {
  description = "Resolver query log configuration."
  value       = aws_route53_resolver_query_log_config.this.id
}
