# Pre-implementation (local branch asset): Technology Selection
# secrets_management = "hashicorp_vault". AWS-side dependencies of a self-managed
# Vault cluster on EKS (Helm chart hashicorp/vault, HA Integrated Storage / Raft):
#   - a dedicated customer managed KMS key for the awskms seal (auto-unseal)
#   - an EKS Pod Identity role for the Vault server service account with only
#     kms:Encrypt, kms:Decrypt and kms:DescribeKey on that key
# Evidence (HashiCorp Vault docs, read 2026-12-11): "awskms seal" configuration
# (region, kms_key_id; required permissions kms:Encrypt, kms:Decrypt,
# kms:DescribeKey; credentials from the AWS SDK default chain).
# AWS Secrets Manager remains the default; this module creates nothing by itself.

locals {
  names = {
    key    = "${var.name_prefix}-kms-vault-unseal"
    alias  = "alias/${var.name_prefix}-kms-vault-unseal"
    role   = "${var.name_prefix}-role-vault-server"
    policy = "${var.name_prefix}-policy-vault-unseal"
  }
}

data "aws_iam_policy_document" "key" {
  statement {
    sid       = "AccountAdministration"
    effect    = "Allow"
    actions   = ["kms:*"]
    resources = ["*"]
    principals {
      type        = "AWS"
      identifiers = ["arn:aws:iam::${var.expected_scope.account_id}:root"]
    }
  }

  statement {
    sid       = "VaultSealUse"
    effect    = "Allow"
    actions   = ["kms:Encrypt", "kms:Decrypt", "kms:DescribeKey"]
    resources = ["*"]
    principals {
      type        = "AWS"
      identifiers = [aws_iam_role.server.arn]
    }
  }
}

resource "aws_kms_key" "unseal" {
  description             = "Vault awskms seal key (${var.name_prefix})"
  key_usage               = "ENCRYPT_DECRYPT"
  enable_key_rotation     = true
  deletion_window_in_days = var.key_deletion_window_days
  policy                  = data.aws_iam_policy_document.key.json
  tags                    = merge(var.tags, { Name = local.names.key, service = "kms" })

  lifecycle {
    prevent_destroy = true
  }
}

resource "aws_kms_alias" "unseal" {
  name          = local.names.alias
  target_key_id = aws_kms_key.unseal.key_id
}

resource "aws_iam_role" "server" {
  name                 = local.names.role
  permissions_boundary = var.permissions_boundary_arn
  assume_role_policy = jsonencode({
    Version   = "2012-10-17"
    Statement = [{ Effect = "Allow", Principal = { Service = "pods.eks.amazonaws.com" }, Action = ["sts:AssumeRole", "sts:TagSession"] }]
  })
  tags = merge(var.tags, { Name = local.names.role, service = "role" })
}

resource "aws_iam_role_policy" "server" {
  name = local.names.policy
  role = aws_iam_role.server.name
  policy = jsonencode({
    Version   = "2012-10-17"
    Statement = [{ Sid = "AwsKmsSeal", Effect = "Allow", Action = ["kms:Encrypt", "kms:Decrypt", "kms:DescribeKey"], Resource = aws_kms_key.unseal.arn }]
  })
}

resource "aws_eks_pod_identity_association" "server" {
  cluster_name    = var.cluster_name
  namespace       = var.vault_namespace
  service_account = var.vault_service_account
  role_arn        = aws_iam_role.server.arn
  tags            = merge(var.tags, { Name = "${var.cluster_name}-pod-identity-vault", service = "eks" })
}
