output "role_arn" {
  description = "ARN of the Datadog-assumed AWS role; null without AWS integration."
  value       = local.aws_integration_enabled ? module.role[0].role_arn : null
}

output "logs_index_name" {
  description = "General-purpose environment logs index name; null when disabled."
  value       = module.config.logs_index_name
}

output "monitor_ids" {
  description = "APM and Kubernetes monitor IDs; empty when APM is disabled."
  value       = module.config.monitor_ids
}

output "siem_rule_ids" {
  description = "Legacy rule IDs only. Native Lake rules require independently reviewed inbound mapping."
  value       = module.config.siem_rule_ids
}

output "aws_external_id" {
  description = "Vendor-issued STS trust metadata."
  value       = local.aws_integration_enabled ? datadog_integration_aws_external_id.this[0].id : null
}

output "security_lake_ingestion_candidate" {
  value = var.security_lake == null ? null : {
    account_id     = var.aws.account_id
    region         = var.security_lake.region
    bucket_arn     = var.security_lake.bucket_arn
    source_names   = sort(tolist(var.security_lake.source_names))
    source_version = "2.0"
    kms_key_arn    = var.security_lake.kms_key_arn
    source_prefixes = sort([for source in var.security_lake.source_names :
      "aws/${source}/2.0/region=${var.security_lake.region}/accountId=${var.aws.account_id}/"
    ])
    role_arn       = module.role[0].role_arn
    external_id    = datadog_integration_aws_external_id.this[0].id
    status         = "NOT_READY"
  }
}
