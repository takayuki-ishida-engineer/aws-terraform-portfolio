output "role_arn" {
  description = "ARN of the Sumo Logic-assumed CloudTrail read role."
  value       = module.role.role_arn
}

output "collector_id" {
  description = "Hosted collector ID (in-cluster collection writes to its own sources configured with the Helm chart)."
  value       = module.config.collector_id
}

output "partition_name" {
  description = "Security partition with the environment retention."
  value       = module.config.partition_name
}

output "cloudtrail_source_candidate" {
  description = "Non-secret external source provisioning candidate; not a readiness assertion."
  value = {
    schema           = "sumologic-cloudtrail-source/v1"
    project          = var.project
    environment      = var.environment
    deployment       = var.sumo.deployment
    collector_id     = module.config.collector_id
    name             = "${local.name_prefix}-cloudtrail"
    category         = local.category
    bucket_name      = local.bucket_name
    path_expression  = "${var.cloudtrail.prefix}*"
    role_arn         = module.role.role_arn
    scan_interval_ms = var.scan_interval_ms
    owned_source_id  = null
  }
}
