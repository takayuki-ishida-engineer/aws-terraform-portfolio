output "collector_id" {
  description = "Hosted collector ID (in-cluster collection writes to its own sources configured with the Helm chart)."
  value       = sumologic_collector.this.id
}

output "partition_name" {
  description = "Security partition with the environment retention."
  value       = sumologic_partition.security.name
}

output "cse_rule_ids" {
  description = "Disabled native match rule IDs by caller key."
  value       = { for key, rule in sumologic_cse_match_rule.this : key => rule.id }
}
