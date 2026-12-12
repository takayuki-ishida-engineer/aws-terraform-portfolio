output "role_arns" {
  description = "Pod Identity role ARN per add-on (privateca-issuer, policy-controller, dbt)."
  value       = { for k, r in aws_iam_role.this : k => r.arn }
}

output "bindings" {
  description = "Namespace and ServiceAccount per add-on; the Kubernetes manifests must use exactly these names."
  value       = { for k, v in local.identities : k => { namespace = v.namespace, service_account = v.service_account } }
}
