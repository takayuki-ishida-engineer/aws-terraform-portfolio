# Pre-implementation (local branch asset): EKS add-ons that the eks_platform Core
# module does not own. Kept out of eks_platform so the Core module, its address set
# and its closure-pinned checker stay unchanged; the platform-addons Closed Draft
# root calls this module with a null-default input.
#
# Evidence (AWS EKS User Guide, read 2026-12-11):
# - "Set up the Amazon EKS Pod Identity Agent": add-on eks-pod-identity-agent, a
#   DaemonSet on every node; Pod Identity associations need it.
# - "Use Kubernetes volume storage with Amazon EBS": add-on aws-ebs-csi-driver,
#   controller service account kube-system/ebs-csi-controller-sa, AWS managed policy
#   AmazonEBSCSIDriverPolicyV2, Pod Identity suggested over IRSA. A customer managed
#   KMS key needs the grant and key-use statements below.
#
# - pass 8, "CSI snapshot controller" add-on (snapshot-controller): VolumeSnapshot CRDs
#   and controller; no AWS permissions of its own (the EBS CSI driver role creates the
#   EBS snapshots).
#
# Security: no configuration overrides (defaults of the AWS managed add-on), conflict
# resolution NONE so an existing self-managed installation is never overwritten,
# preserve=false so deletion removes the add-on objects it created.

locals {
  ebs_csi_enabled   = var.ebs_csi_driver != null
  ebs_csi_role_name = "${var.name_prefix}-role-ebs-csi"
  ebs_csi_kms       = local.ebs_csi_enabled && try(var.ebs_csi_driver.kms_key_arn, null) != null
}

resource "aws_eks_addon" "pod_identity_agent" {
  cluster_name                = var.cluster_name
  addon_name                  = "eks-pod-identity-agent"
  addon_version               = var.pod_identity_agent_addon_version
  resolve_conflicts_on_create = "NONE"
  resolve_conflicts_on_update = "NONE"
  preserve                    = false
  tags                        = merge(var.tags, { Name = "${var.cluster_name}-pod-identity", service = "eks" })
}

resource "aws_iam_role" "ebs_csi" {
  count                = local.ebs_csi_enabled ? 1 : 0
  name                 = local.ebs_csi_role_name
  permissions_boundary = var.permissions_boundary_arn
  # Pod Identity trust (EKS User Guide "Create the Amazon EKS Pod Identity role"),
  # narrowed to this account and this cluster's associations.
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect    = "Allow"
      Principal = { Service = "pods.eks.amazonaws.com" }
      Action    = ["sts:AssumeRole", "sts:TagSession"]
      Condition = {
        StringEquals = {
          "aws:SourceAccount"                         = var.expected_scope.account_id
          "aws:RequestTag/kubernetes-namespace"       = "kube-system"
          "aws:RequestTag/kubernetes-service-account" = "ebs-csi-controller-sa"
          "aws:RequestTag/eks-cluster-arn"            = "arn:${var.expected_scope.partition}:eks:${var.expected_scope.region}:${var.expected_scope.account_id}:cluster/${var.cluster_name}"
        }
        ArnEquals = { "aws:SourceArn" = "arn:${var.expected_scope.partition}:eks:${var.expected_scope.region}:${var.expected_scope.account_id}:cluster/${var.cluster_name}" }
      }
    }]
  })
  tags = merge(var.tags, { Name = local.ebs_csi_role_name, service = "role" })
}

resource "aws_iam_role_policy_attachment" "ebs_csi" {
  count      = local.ebs_csi_enabled ? 1 : 0
  role       = aws_iam_role.ebs_csi[0].name
  policy_arn = "arn:${var.expected_scope.partition}:iam::aws:policy/service-role/AmazonEBSCSIDriverPolicyV2"
}

resource "aws_iam_role_policy" "ebs_csi_kms" {
  count = local.ebs_csi_kms ? 1 : 0
  name  = "${var.name_prefix}-policy-ebs-csi-kms"
  role  = aws_iam_role.ebs_csi[0].name
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Sid       = "GrantsForAttachedVolumes"
        Effect    = "Allow"
        Action    = ["kms:CreateGrant"]
        Resource  = var.ebs_csi_driver.kms_key_arn
        Condition = { Bool = { "kms:GrantIsForAWSResource" = "true" } }
      },
      {
        Sid       = "ManageVolumeGrantsThroughEc2"
        Effect    = "Allow"
        Action    = ["kms:ListGrants", "kms:RevokeGrant"]
        Resource  = var.ebs_csi_driver.kms_key_arn
        Condition = { StringEquals = { "kms:ViaService" = "ec2.${var.expected_scope.region}.amazonaws.com" } }
      },
      {
        Sid       = "VolumeKeyUseThroughEc2"
        Effect    = "Allow"
        Action    = ["kms:Encrypt", "kms:Decrypt", "kms:ReEncrypt*", "kms:GenerateDataKey*", "kms:DescribeKey"]
        Resource  = var.ebs_csi_driver.kms_key_arn
        Condition = { StringEquals = { "kms:ViaService" = "ec2.${var.expected_scope.region}.amazonaws.com" } }
      },
    ]
  })
}

resource "aws_eks_addon" "ebs_csi" {
  count                       = local.ebs_csi_enabled ? 1 : 0
  cluster_name                = var.cluster_name
  addon_name                  = "aws-ebs-csi-driver"
  addon_version               = var.ebs_csi_driver.addon_version
  resolve_conflicts_on_create = "NONE"
  resolve_conflicts_on_update = "NONE"
  preserve                    = false

  pod_identity_association {
    role_arn        = aws_iam_role.ebs_csi[0].arn
    service_account = "ebs-csi-controller-sa"
  }

  tags       = merge(var.tags, { Name = "${var.cluster_name}-ebs-csi", service = "eks" })
  depends_on = [aws_eks_addon.pod_identity_agent, aws_iam_role_policy_attachment.ebs_csi, aws_iam_role_policy.ebs_csi_kms]
}

resource "aws_eks_addon" "snapshot_controller" {
  count                       = var.snapshot_controller == null ? 0 : 1
  cluster_name                = var.cluster_name
  addon_name                  = "snapshot-controller"
  addon_version               = var.snapshot_controller.addon_version
  resolve_conflicts_on_create = "NONE"
  resolve_conflicts_on_update = "NONE"
  preserve                    = false
  tags                        = merge(var.tags, { Name = "${var.cluster_name}-snapshot", service = "eks" })
  depends_on                  = [aws_eks_addon.ebs_csi]
}
