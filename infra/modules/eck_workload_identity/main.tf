locals {
  prefix          = "${var.expected_scope.project}-${var.expected_scope.environment}"
  namespace       = "elastic"
  snapshot_sa     = "${var.expected_scope.project}-es-snapshot"
  agent_sa        = "${var.expected_scope.project}-security-lake-agent"
  cluster_arn     = "arn:aws:eks:ca-central-1:${var.expected_scope.account_id}:cluster/${var.cluster_name}"
  oidc_issuer     = trimprefix(var.snapshot.oidc_provider_arn, "arn:aws:iam::${var.expected_scope.account_id}:oidc-provider/")
  snapshot_role   = "${local.prefix}-role-es-snapshot"
  snapshot_policy = "${local.prefix}-policy-es-snapshot"
  agent_role      = "${local.prefix}-role-security-lake-agent"
  agent_policy    = "${local.prefix}-policy-security-lake-agent"
  base_path       = "elasticsearch"
  objects         = "${var.snapshot.bucket_arn}/${local.base_path}/*"
}

resource "aws_iam_role" "snapshot" {
  name                 = local.snapshot_role
  permissions_boundary = var.permissions_boundary_arn
  max_session_duration = 3600
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect    = "Allow"
      Principal = { Federated = var.snapshot.oidc_provider_arn }
      Action    = "sts:AssumeRoleWithWebIdentity"
      Condition = {
        StringEquals = {
          "${local.oidc_issuer}:aud" = "sts.amazonaws.com"
          "${local.oidc_issuer}:sub" = "system:serviceaccount:${local.namespace}:${local.snapshot_sa}"
        }
      }
    }]
  })
  tags = merge(var.tags, { Name = local.snapshot_role, service = "role" })

  lifecycle {
    precondition {
      condition     = length(local.snapshot_role) <= 64 && length(local.snapshot_policy) <= 128
      error_message = "Snapshot role and policy names must fit IAM limits."
    }
  }
}

resource "aws_iam_role_policy" "snapshot" {
  name = local.snapshot_policy
  role = aws_iam_role.snapshot.id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = concat([
      {
        Effect   = "Allow"
        Action   = ["s3:GetBucketLocation"]
        Resource = var.snapshot.bucket_arn
      },
      {
        Effect   = "Allow"
        Action   = ["s3:ListBucket", "s3:ListBucketVersions", "s3:ListBucketMultipartUploads"]
        Resource = var.snapshot.bucket_arn
        Condition = {
          StringLike = { "s3:prefix" = [local.base_path, "${local.base_path}/*"] }
        }
      },
      {
        Effect   = "Allow"
        Action   = ["s3:GetObject", "s3:PutObject", "s3:DeleteObject", "s3:AbortMultipartUpload", "s3:ListMultipartUploadParts"]
        Resource = local.objects
      }
      ], var.snapshot.encryption_mode == "sse_kms" ? [{
        Effect   = "Allow"
        Action   = ["kms:Decrypt", "kms:GenerateDataKey"]
        Resource = var.snapshot.kms_key_arn
        Condition = {
          StringEquals = { "kms:ViaService" = "s3.ca-central-1.amazonaws.com" }
          StringLike   = { "kms:EncryptionContext:aws:s3:arn" = local.objects }
        }
    }] : [])
  })
}

resource "aws_iam_role" "security_lake_agent" {
  for_each             = var.security_lake_agent == null ? {} : { candidate = var.security_lake_agent }
  name                 = local.agent_role
  permissions_boundary = var.permissions_boundary_arn
  max_session_duration = 3600
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect    = "Allow"
      Principal = { Service = "pods.eks.amazonaws.com" }
      Action    = ["sts:AssumeRole", "sts:TagSession"]
      Condition = {
        StringEquals = {
          "aws:RequestTag/eks-cluster-arn"            = local.cluster_arn
          "aws:RequestTag/eks-cluster-name"           = var.cluster_name
          "aws:RequestTag/kubernetes-namespace"       = local.namespace
          "aws:RequestTag/kubernetes-service-account" = local.agent_sa
        }
      }
    }]
  })
  tags = merge(var.tags, { Name = local.agent_role, service = "role" })

  lifecycle {
    precondition {
      condition     = length(local.agent_role) <= 64 && length(local.agent_policy) <= 128
      error_message = "Collector role and policy names must fit IAM limits."
    }
    precondition {
      condition = try(!contains([
        for role in [local.snapshot_role, local.agent_role] : "arn:aws:iam::${var.expected_scope.account_id}:role/${role}"
      ], each.value.subscriber_role_arn), false)
      error_message = "The Security Lake subscriber must be distinct from both ECK workload roles."
    }
  }
}

resource "aws_iam_role_policy" "security_lake_agent" {
  for_each = var.security_lake_agent == null ? {} : { candidate = var.security_lake_agent }
  name     = local.agent_policy
  role     = aws_iam_role.security_lake_agent[each.key].id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect    = "Allow"
      Action    = "sts:AssumeRole"
      Resource  = each.value.subscriber_role_arn
      Condition = { StringEquals = { "sts:ExternalId" = each.value.external_id } }
    }]
  })
}

resource "aws_eks_pod_identity_association" "security_lake_agent" {
  for_each             = var.security_lake_agent == null ? {} : { candidate = var.security_lake_agent }
  cluster_name         = var.cluster_name
  namespace            = local.namespace
  service_account      = local.agent_sa
  role_arn             = aws_iam_role.security_lake_agent[each.key].arn
  disable_session_tags = false
  depends_on           = [aws_iam_role_policy.security_lake_agent]
  tags                 = merge(var.tags, { Name = "${var.cluster_name}-pod-identity-security-lake-agent", service = "eks" })
}
