resource "aws_eks_addon" "vpc_cni" {
  cluster_name                = aws_eks_cluster.this.name
  addon_name                  = "vpc-cni"
  addon_version               = var.addon_versions.vpc_cni
  service_account_role_arn    = aws_iam_role.cni.arn
  resolve_conflicts_on_create = "NONE"
  resolve_conflicts_on_update = "NONE"
  configuration_values        = jsonencode({})
  preserve                    = false
  tags                        = merge(var.tags, { Name = "${local.cluster_name}-cni", service = "eks" })
  depends_on                  = [aws_iam_role_policy_attachment.cni]
}
resource "aws_eks_addon" "kube_proxy" {
  cluster_name                = aws_eks_cluster.this.name
  addon_name                  = "kube-proxy"
  addon_version               = var.addon_versions.kube_proxy
  resolve_conflicts_on_create = "NONE"
  resolve_conflicts_on_update = "NONE"
  configuration_values        = jsonencode({})
  preserve                    = false
  tags                        = merge(var.tags, { Name = "${local.cluster_name}-kube-proxy", service = "eks" })
}
resource "aws_eks_addon" "coredns" {
  cluster_name                = aws_eks_cluster.this.name
  addon_name                  = "coredns"
  addon_version               = var.addon_versions.coredns
  resolve_conflicts_on_create = "NONE"
  resolve_conflicts_on_update = "NONE"
  configuration_values        = jsonencode({})
  preserve                    = false
  tags                        = merge(var.tags, { Name = "${local.cluster_name}-coredns", service = "eks" })
  depends_on                  = [aws_eks_node_group.this]
}
# Pre-implementation (local branch asset): optional EKS Pod Identity Agent add-on,
# required by EKS Pod Identity associations (Karpenter controller, CloudWatch
# Observability agent). null (default) creates nothing.
resource "aws_eks_addon" "pod_identity_agent" {
  count                       = var.pod_identity_agent_addon_version == null ? 0 : 1
  cluster_name                = aws_eks_cluster.this.name
  addon_name                  = "eks-pod-identity-agent"
  addon_version               = var.pod_identity_agent_addon_version
  resolve_conflicts_on_create = "NONE"
  resolve_conflicts_on_update = "NONE"
  configuration_values        = jsonencode({})
  preserve                    = false
  tags                        = merge(var.tags, { Name = "${local.cluster_name}-pod-identity", service = "eks" })
  depends_on                  = [aws_eks_node_group.this]
}
