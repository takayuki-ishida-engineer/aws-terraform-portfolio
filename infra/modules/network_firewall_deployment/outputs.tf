output "firewall_arn" {
  description = "ARN of the firewall."
  value       = aws_networkfirewall_firewall.this.arn
}

output "endpoint_ids_by_az" {
  description = "Firewall endpoint ID per AZ. An AZ without an attached endpoint is missing here, so its protected subnets keep no default route."
  value = {
    for s in try(aws_networkfirewall_firewall.this.firewall_status[0].sync_states, []) : s.availability_zone => s.attachment[0].endpoint_id
    if try(s.attachment[0].endpoint_id, "") != ""
  }
}

output "log_group_names" {
  description = "Alert and flow log group names."
  value       = { for k, m in module.logs : k => m.log_group_name }
}

output "configured" {
  description = "Configured facts for the firewall readiness record of the network root. Not an observation of traffic or logs."
  value = {
    vpc_id              = var.vpc_id
    firewall_arn        = aws_networkfirewall_firewall.this.arn
    firewall_policy_arn = aws_networkfirewall_firewall.this.firewall_policy_arn
    availability_zones  = sort(keys(var.firewall_subnet_ids_by_az))
    log_types           = sort([for c in one(aws_networkfirewall_logging_configuration.this.logging_configuration).log_destination_config : c.log_type])
  }
}
