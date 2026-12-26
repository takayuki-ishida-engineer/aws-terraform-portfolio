output "pod_identity_agent_addon_arn" {
  description = "eks-pod-identity-agent add-on ARN."
  value       = aws_eks_addon.pod_identity_agent.arn
}

output "ebs_csi_driver" {
  description = "EBS CSI add-on ARN and its Pod Identity role ARN, or null when ebs_csi_driver is null."
  value       = local.ebs_csi_enabled ? { addon_arn = aws_eks_addon.ebs_csi[0].arn, role_arn = aws_iam_role.ebs_csi[0].arn } : null
}

output "snapshot_controller_addon_arn" {
  description = "snapshot-controller add-on ARN, or null when snapshot_controller is null."
  value       = try(aws_eks_addon.snapshot_controller[0].arn, null)
}
