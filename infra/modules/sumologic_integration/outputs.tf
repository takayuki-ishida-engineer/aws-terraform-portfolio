output "role_arn" {
  description = "ARN of the Sumo Logic-assumed CloudTrail read role."
  value       = module.role.role_arn
}

output "collector_id" {
  description = "Hosted collector ID (in-cluster collection writes to its own sources configured with the Helm chart)."
  value       = sumologic_collector.this.id
}

output "partition_name" {
  description = "Security partition with the environment retention."
  value       = sumologic_partition.security.name
}
