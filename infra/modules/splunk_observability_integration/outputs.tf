output "role_arn" {
  description = "ARN of the Splunk Observability Cloud-assumed read role."
  value       = module.role.role_arn
}

output "integration_id" {
  description = "Splunk Observability Cloud AWS integration ID."
  value       = signalfx_aws_integration.this.id
}

output "detector_ids" {
  description = "Detector IDs by purpose."
  value       = module.config.detector_ids
}
