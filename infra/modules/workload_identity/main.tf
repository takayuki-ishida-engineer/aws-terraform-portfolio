# Pre-implementation (local branch asset): Architecture 01/02 "Workload Identity
# binding" and "Secret access binding" for one application. Creates the application's
# IAM role, EKS Pod Identity association, least-privilege Secrets Manager read access
# (consumed by the Secrets Store CSI AWS provider with usePodIdentity) and optional
# IAM database authentication (rds-db:connect) for named database users.
#
# Evidence (read 2026-12-11): Amazon EKS User Guide "Pod Identity" (trust principal
# pods.eks.amazonaws.com with sts:AssumeRole and sts:TagSession; session tags
# eks-cluster-arn, eks-cluster-name, kubernetes-namespace, kubernetes-service-account);
# AWS Secrets Manager "Use Secrets Manager secrets in Amazon EKS" (ASCP needs
# secretsmanager:GetSecretValue and DescribeSecret; kms:Decrypt for a customer managed
# key); Amazon RDS "Creating and using an IAM policy for IAM database access"
# (rds-db:connect on arn:aws:rds-db:region:account:dbuser:DbiResourceId/db-user-name).
#
# The application never receives the database master secret: database access is the
# IAM token for its own database user, and Secrets Manager access is limited to the
# listed application secrets.

data "aws_partition" "current" {}

locals {
  partition = data.aws_partition.current.partition
  region    = var.expected_scope.region
  account   = var.expected_scope.account_id
  role_name = "${var.name_prefix}-role-${var.application}"
  db_user_arns = var.database_iam_auth == null ? [] : sort([
    for user in var.database_iam_auth.db_users :
    "arn:${local.partition}:rds-db:${local.region}:${local.account}:dbuser:${var.database_iam_auth.resource_id}/${user}"
  ])
  statements = concat(
    length(var.secret_arns) == 0 ? [] : [{
      Sid      = "ReadApplicationSecrets"
      Effect   = "Allow"
      Action   = ["secretsmanager:GetSecretValue", "secretsmanager:DescribeSecret"]
      Resource = sort(tolist(var.secret_arns))
    }],
    length(var.secret_kms_key_arns) == 0 ? [] : [{
      Sid       = "DecryptApplicationSecretsViaSecretsManager"
      Effect    = "Allow"
      Action    = ["kms:Decrypt"]
      Resource  = sort(tolist(var.secret_kms_key_arns))
      Condition = { StringEquals = { "kms:ViaService" = "secretsmanager.${local.region}.amazonaws.com" } }
    }],
    length(local.db_user_arns) == 0 ? [] : [{
      Sid      = "ConnectAsApplicationDatabaseUsers"
      Effect   = "Allow"
      Action   = ["rds-db:connect"]
      Resource = local.db_user_arns
    }]
  )
}

resource "aws_iam_role" "workload" {
  name                 = local.role_name
  description          = "EKS Pod Identity role for ${var.namespace}/${var.service_account}"
  max_session_duration = 3600
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Sid       = "EksPodIdentityForOneServiceAccount"
      Effect    = "Allow"
      Principal = { Service = "pods.eks.amazonaws.com" }
      Action    = ["sts:AssumeRole", "sts:TagSession"]
      Condition = {
        StringEquals = {
          "aws:RequestTag/eks-cluster-name"           = var.cluster_name
          "aws:RequestTag/kubernetes-namespace"       = var.namespace
          "aws:RequestTag/kubernetes-service-account" = var.service_account
        }
      }
    }]
  })
  tags = merge(var.tags, { Name = local.role_name, service = "role" })

  lifecycle {
    precondition {
      condition     = length(local.statements) > 0
      error_message = "A workload identity needs at least one secret ARN or database user."
    }
  }
}

resource "aws_iam_role_policy" "workload" {
  name   = "${var.name_prefix}-policy-${var.application}"
  role   = aws_iam_role.workload.id
  policy = jsonencode({ Version = "2012-10-17", Statement = local.statements })
}

resource "aws_eks_pod_identity_association" "workload" {
  cluster_name    = var.cluster_name
  namespace       = var.namespace
  service_account = var.service_account
  role_arn        = aws_iam_role.workload.arn
  tags            = merge(var.tags, { Name = "${var.cluster_name}-pod-identity-${var.application}", service = "eks" })
  depends_on      = [aws_iam_role_policy.workload]
}
