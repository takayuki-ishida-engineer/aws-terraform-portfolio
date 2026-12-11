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
