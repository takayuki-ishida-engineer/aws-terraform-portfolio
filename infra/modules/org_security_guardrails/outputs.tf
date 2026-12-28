output "documents" {
  description = "Policy type and JSON document per purpose, for the review by the organization owner."
  value       = { for k, d in local.documents : k => { type = d.type, content = d.content } }
}

output "policy_ids" {
  description = "Policy ID per purpose."
  value       = { for k, p in aws_organizations_policy.this : k => p.id }
}

output "attachments" {
  description = "Requested attachments. Empty until target_ids is set."
  value       = { for k, a in local.attachments : k => a.target }
}
