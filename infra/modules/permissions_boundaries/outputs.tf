output "policy_arns" {
  description = "Boundary ARN per role class (workload, controller, service, person)."
  value       = { for k, p in aws_iam_policy.this : k => p.arn }
}

output "policy_names" {
  description = "Boundary name per role class. A permission set names the policy, which must exist in every target account."
  value       = { for k, p in aws_iam_policy.this : k => p.name }
}

output "policy_sha256" {
  description = "Digest per boundary document, for the boundary reference of the access root."
  value       = { for k, d in local.documents : k => sha256(d) }
}

output "documents" {
  description = "Boundary documents."
  value       = local.documents
}
