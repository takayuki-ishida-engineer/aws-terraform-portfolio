output "workspace_arn" {
  description = "AMP workspace ARN receiving remote_write."
  value       = local.workspace_arn
}

output "remote_write_url" {
  description = "Documented AMP remote_write endpoint for this workspace."
  value       = "https://aps-workspaces.${local.region}.amazonaws.com/workspaces/${local.workspace_id}/api/v1/remote_write"
}

output "ingest_role_arn" {
  description = "Pod Identity role with aps:RemoteWrite on the workspace only."
  value       = aws_iam_role.ingest.arn
}

output "bindings" {
  description = "Non-secret candidate metadata by stable association key. Readiness requires separate evidence."
  value = {
    for key, association in aws_eks_pod_identity_association.ingest : key => {
      namespace       = association.namespace
      service_account = association.service_account
      association_id  = association.id
      role_arn        = association.role_arn
      cluster_name    = association.cluster_name
      workspace_arn   = var.workspace_arn
    }
  }
}
