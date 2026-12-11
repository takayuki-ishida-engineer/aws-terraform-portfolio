output "cluster_name" { value = aws_eks_cluster.this.name }
output "cluster_arn" { value = aws_eks_cluster.this.arn }
output "endpoint" { value = aws_eks_cluster.this.endpoint }
output "certificate_authority_data" {
  description = "Public CA data, not a client credential or token."
  value       = aws_eks_cluster.this.certificate_authority[0].data
}
output "oidc_issuer" { value = aws_eks_cluster.this.identity[0].oidc[0].issuer }
output "oidc_provider_arn" { value = aws_iam_openid_connect_provider.cluster.arn }
output "node_group_arn" { value = aws_eks_node_group.this.arn }
output "security_group_ids" {
  description = "Actual attached custom groups plus AWS-created managed cluster group; managed defaults are not hardened/owned here."
  value       = { cluster = aws_security_group.cluster.id, nodes = aws_security_group.nodes.id, eks_managed = aws_eks_cluster.this.vpc_config[0].cluster_security_group_id }
}
output "role_arns" { value = { cluster = aws_iam_role.cluster.arn, nodes = aws_iam_role.nodes.arn, cni = aws_iam_role.cni.arn } }
output "access_entry_arns" { value = { bootstrap = aws_eks_access_entry.bootstrap.access_entry_arn, namespaced = { for k, e in aws_eks_access_entry.namespace : k => e.access_entry_arn } } }
output "addon_arns" { value = { vpc_cni = aws_eks_addon.vpc_cni.arn, kube_proxy = aws_eks_addon.kube_proxy.arn, coredns = aws_eks_addon.coredns.arn } }
output "log_group_arn" { value = aws_cloudwatch_log_group.cluster.arn }
output "node_group_arns_by_az" {
  description = "Platform node group ARNs keyed by AZ when node_group_topology is per_az_active_active; otherwise the single group under the key \"all\"."
  value       = var.node_group_topology == "per_az_active_active" ? merge({ (local.node_group_first) = aws_eks_node_group.this.arn }, { for az, g in aws_eks_node_group.additional_az : az => g.arn }) : { all = aws_eks_node_group.this.arn }
}
output "pod_identity_agent_addon_arn" {
  description = "eks-pod-identity-agent add-on ARN, or null when not enabled."
  value       = try(aws_eks_addon.pod_identity_agent[0].arn, null)
}

output "ebs_csi_driver" {
  description = "EBS CSI add-on ARN and its Pod Identity role ARN (null when ebs_csi_driver is null)."
  value       = local.ebs_csi_enabled ? { addon_arn = aws_eks_addon.ebs_csi[0].arn, role_arn = aws_iam_role.ebs_csi[0].arn } : null
}
