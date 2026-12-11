output "workspace_id" {
  value = aws_grafana_workspace.this.id
}

output "workspace_endpoint" {
  description = "Workspace URL host; reachable only through the listed interface endpoints."
  value       = aws_grafana_workspace.this.endpoint
}

output "role_arn" {
  value = aws_iam_role.workspace.arn
}
