output "role_arn" {
  description = "ARN of the Dynatrace-assumed monitoring role."
  value       = module.role.role_arn
}

output "management_zone_id" {
  description = "Management zone scoping this environment."
  value       = dynatrace_management_zone_v2.this.id
}

output "alerting_profile_id" {
  description = "Alerting profile; problem notifications attach to it in Dynatrace."
  value       = dynatrace_alerting.this.id
}
