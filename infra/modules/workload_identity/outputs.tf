output "role_arn" {
  description = "Workload IAM role ARN."
  value       = aws_iam_role.workload.arn
}

output "pod_identity_association_id" {
  description = "EKS Pod Identity association ID."
  value       = aws_eks_pod_identity_association.workload.association_id
}

output "binding" {
  description = "Non-secret binding summary for the GitOps substitution ConfigMap and review."
  value = {
    identity_kind       = var.identity_kind
    cluster_arn         = local.cluster_arn
    secret_kms_bindings = var.secret_kms_bindings
    kms_binding_mode = length(var.secret_kms_bindings) > 0 ? "explicit" : (
      length(var.secret_kms_key_arns) > 0 ? "legacy_application" : "none"
    )
    namespace       = var.namespace
    service_account = var.service_account
    secret_arns     = sort(tolist(var.secret_arns))
    db_user_arns    = local.db_user_arns
  }
}
