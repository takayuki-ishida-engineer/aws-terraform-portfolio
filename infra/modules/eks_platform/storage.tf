# Pre-implementation (local branch asset): optional Amazon EBS CSI driver add-on for
# persistent volumes (Architecture 02 "Storage" group: PVC / PV / StorageClass /
# VolumeAttachment / EBS CSI Driver). null (default) creates nothing.
# Evidence (AWS EKS User Guide "Use Kubernetes volume storage with Amazon EBS",
# read 2026-12-11): add-on aws-ebs-csi-driver, controller service account
# kube-system/ebs-csi-controller-sa, managed policy AmazonEBSCSIDriverPolicyV2,
# EKS Pod Identity suggested over IRSA. A customer managed KMS key needs the
# additional grant / key-use permissions below.

locals {
  ebs_csi_enabled   = var.ebs_csi_driver != null
  ebs_csi_role_name = "${var.name_prefix}-role-ebs-csi"
}

resource "aws_iam_role" "ebs_csi" {
  count = local.ebs_csi_enabled ? 1 : 0
  name  = local.ebs_csi_role_name
  assume_role_policy = jsonencode({
    Version   = "2012-10-17"
    Statement = [{ Effect = "Allow", Principal = { Service = "pods.eks.amazonaws.com" }, Action = ["sts:AssumeRole", "sts:TagSession"] }]
  })
  tags = merge(var.tags, { Name = local.ebs_csi_role_name, service = "role" })
}

resource "aws_iam_role_policy_attachment" "ebs_csi" {
  count      = local.ebs_csi_enabled ? 1 : 0
  role       = aws_iam_role.ebs_csi[0].name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AmazonEBSCSIDriverPolicyV2"
}

resource "aws_iam_role_policy" "ebs_csi_kms" {
  count = local.ebs_csi_enabled && try(var.ebs_csi_driver.kms_key_arn, null) != null ? 1 : 0
  name  = "${var.name_prefix}-policy-ebs-csi-kms"
  role  = aws_iam_role.ebs_csi[0].name
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Sid       = "GrantsForAttachedVolumes"
        Effect    = "Allow"
        Action    = ["kms:CreateGrant", "kms:ListGrants", "kms:RevokeGrant"]
        Resource  = var.ebs_csi_driver.kms_key_arn
        Condition = { Bool = { "kms:GrantIsForAWSResource" = "true" } }
      },
      {
        Sid      = "VolumeKeyUse"
        Effect   = "Allow"
        Action   = ["kms:Encrypt", "kms:Decrypt", "kms:ReEncrypt*", "kms:GenerateDataKey*", "kms:DescribeKey"]
        Resource = var.ebs_csi_driver.kms_key_arn
      },
    ]
  })
}

resource "aws_eks_addon" "ebs_csi" {
  count                       = local.ebs_csi_enabled ? 1 : 0
  cluster_name                = aws_eks_cluster.this.name
  addon_name                  = "aws-ebs-csi-driver"
  addon_version               = var.ebs_csi_driver.addon_version
  resolve_conflicts_on_create = "NONE"
  resolve_conflicts_on_update = "NONE"
  configuration_values        = jsonencode({})
  preserve                    = false

  pod_identity_association {
    role_arn        = aws_iam_role.ebs_csi[0].arn
    service_account = "ebs-csi-controller-sa"
  }

  tags       = merge(var.tags, { Name = "${local.cluster_name}-ebs-csi", service = "eks" })
  depends_on = [aws_eks_addon.pod_identity_agent, aws_iam_role_policy_attachment.ebs_csi]

  lifecycle {
    precondition {
      condition     = var.pod_identity_agent_addon_version != null
      error_message = "ebs_csi_driver uses EKS Pod Identity and needs pod_identity_agent_addon_version."
    }
  }
}
