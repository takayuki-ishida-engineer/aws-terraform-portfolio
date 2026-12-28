output "query_role_arn" {
  value = aws_iam_role.query.arn
}

output "association_id" {
  value = aws_eks_pod_identity_association.query.id
}

output "workspace_arn" {
  value = var.workspace_arn
}

output "query_url" {
  value = local.query_url
}

output "binding" {
  description = "Non-secret query metadata for a future trusted handoff."
  value = {
    cluster_arn     = local.cluster_arn
    cluster_name    = var.cluster_name
    namespace       = var.namespace
    service_account = var.service_account
    workspace_arn   = var.workspace_arn
    query_role_arn  = aws_iam_role.query.arn
    association_id  = aws_eks_pod_identity_association.query.id
    query_url       = local.query_url
  }
}
