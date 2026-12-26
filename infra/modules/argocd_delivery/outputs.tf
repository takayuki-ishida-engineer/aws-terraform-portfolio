output "delivery" {
  description = "Capability, its role and the only namespaces it may write. Input of the admission renderer (role name) and of the access entries (forbidden principal)."
  value = {
    capability_name = aws_eks_capability.argocd.capability_name
    role_arn        = "arn:aws:iam::${var.scope.account_id}:role/${local.role_name}"
    role_name       = local.role_name
    namespaces      = local.namespaces
    removal         = "applications, leftovers readback, capability, access entry"
  }
}
