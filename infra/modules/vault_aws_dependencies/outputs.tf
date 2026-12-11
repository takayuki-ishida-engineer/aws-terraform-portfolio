output "unseal_key_arn" {
  description = "KMS key ARN for the Vault awskms seal (kms_key_id)."
  value       = aws_kms_key.unseal.arn
}

output "server_role_arn" {
  description = "Pod Identity role of the Vault server service account."
  value       = aws_iam_role.server.arn
}

output "helm_seal_inputs" {
  description = "Values rendered into kubernetes/gitops/vault/values-server.template.yaml."
  value = {
    region     = var.expected_scope.region
    kms_key_id = aws_kms_key.unseal.key_id
  }
}
