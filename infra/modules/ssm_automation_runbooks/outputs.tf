output "document_names" {
  description = "Automation document name per runbook (asg-refresh, db-snapshot)."
  value       = { for k, d in aws_ssm_document.this : k => d.name }
}

output "automation_role_arn" {
  description = "Role that the runbooks assume (null when no runbook is configured)."
  value       = length(aws_iam_role.this) == 0 ? null : aws_iam_role.this[0].arn
}

output "maintenance_window_task_ids" {
  description = "Registered maintenance window task IDs."
  value       = { for k, t in aws_ssm_maintenance_window_task.this : k => t.window_task_id }
}
