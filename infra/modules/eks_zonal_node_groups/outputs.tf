output "node_group_arns_by_az" {
  description = "Managed node group ARN per Availability Zone."
  value       = { for az, g in aws_eks_node_group.this : az => g.arn }
}

output "node_group_names_by_az" {
  description = "Managed node group name per Availability Zone."
  value       = { for az, g in aws_eks_node_group.this : az => g.node_group_name }
}

output "launch_template_id" {
  description = "Shared hardened launch template ID."
  value       = aws_launch_template.this.id
}

output "autoscaling_group_names_by_az" {
  value = { for az, g in aws_eks_node_group.this : az => sort(flatten([for r in g.resources : [for a in r.autoscaling_groups : a.name]])) }
}

output "subnet_ids_by_az" {
  value = { for az, g in aws_eks_node_group.this : az => sort(tolist(g.subnet_ids)) }
}
