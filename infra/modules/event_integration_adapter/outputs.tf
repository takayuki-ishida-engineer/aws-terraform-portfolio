output "queue_arns" {
  description = "Event queue and DLQ."
  value       = { events = aws_sqs_queue.events.arn, dlq = aws_sqs_queue.dlq.arn }
}

output "function_arn" {
  description = "Forwarder function."
  value       = module.forwarder.function_arn
}

output "dedupe_table_name" {
  description = "Deduplication table."
  value       = aws_dynamodb_table.dedupe.name
}

output "security_group_id" {
  description = "Forwarder security group (for firewall or endpoint policies)."
  value       = aws_security_group.forwarder.id
}

output "egress_requirements" {
  description = "Destinations the forwarder must reach: the endpoint host (add to the Network Firewall allowed_domains) and the AWS APIs it calls (VPC interface endpoints or NAT)."
  value = {
    allowed_domains   = sort(tolist(var.destination.allowed_hosts))
    aws_api_endpoints = compact(["sqs", "dynamodb (gateway)", "logs", var.destination.secret_arn == null ? "" : "secretsmanager", "kms"])
  }
}

output "alarm_names" {
  description = "Alarm names."
  value       = { for k, a in aws_cloudwatch_metric_alarm.this : k => a.alarm_name }
}

output "dedupe_table_arn" {
  value = aws_dynamodb_table.dedupe.arn
}

output "queue_key_arn" {
  value = aws_sqs_queue.events.kms_master_key_id == aws_sqs_queue.dlq.kms_master_key_id ? aws_sqs_queue.events.kms_master_key_id : null
}

output "forwarder_identity" {
  value = {
    log_group_arn      = module.forwarder.log_group_arn
    log_kms_key_arn    = module.forwarder.log_kms_key_arn
    execution_role_arn = module.forwarder.execution_role_arn
    vpc_configuration  = module.forwarder.vpc_configuration
  }
}
