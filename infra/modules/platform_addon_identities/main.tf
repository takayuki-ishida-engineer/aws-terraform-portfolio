# EKS Pod Identity roles for platform add-ons that design page 1 places in the cluster
# but that had no AWS identity in source: aws-privateca-issuer (cert-manager + AWS PCA
# Issuer frame), Sigstore policy-controller (Admission Security frame) and dbt (Data
# Workloads frame). Each role trusts pods.eks.amazonaws.com for exactly one
# cluster/namespace/ServiceAccount through the Pod Identity session tags, and carries
# only the actions its add-on calls.

locals {
  account_id = var.expected_scope.account_id
  region     = var.expected_scope.region
  partition  = var.expected_scope.partition

  identities = { for k, v in {
    privateca-issuer = var.privateca_issuer == null ? null : {
      namespace       = var.privateca_issuer.namespace
      service_account = var.privateca_issuer.service_account
      statements = [
        {
          Sid      = "DescribeAndRetrieve"
          Effect   = "Allow"
          Action   = ["acm-pca:DescribeCertificateAuthority", "acm-pca:GetCertificate"]
          Resource = [var.privateca_issuer.ca_arn]
        },
        {
          # End-entity certificates only; the issuer cannot mint subordinate CAs.
          Sid       = "IssueEndEntityOnly"
          Effect    = "Allow"
          Action    = ["acm-pca:IssueCertificate"]
          Resource  = [var.privateca_issuer.ca_arn]
          Condition = { ArnLike = { "acm-pca:TemplateArn" = ["arn:${local.partition}:acm-pca:::template/EndEntityCertificate/V1"] } }
        },
      ]
    }
    policy-controller = var.policy_controller == null ? null : {
      namespace       = var.policy_controller.namespace
      service_account = var.policy_controller.service_account
      statements = [
        {
          # GetAuthorizationToken has no resource-level permission.
          Sid      = "EcrToken"
          Effect   = "Allow"
          Action   = ["ecr:GetAuthorizationToken"]
          Resource = ["*"]
        },
        {
          Sid      = "ReadSignaturesAndAttestations"
          Effect   = "Allow"
          Action   = ["ecr:BatchGetImage", "ecr:GetDownloadUrlForLayer", "ecr:BatchCheckLayerAvailability", "ecr:DescribeImages"]
          Resource = [for r in sort(tolist(var.policy_controller.repository_names)) : "arn:${local.partition}:ecr:${local.region}:${local.account_id}:repository/${r}"]
        },
      ]
    }
    dbt = var.dbt == null ? null : {
      namespace       = var.dbt.namespace
      service_account = var.dbt.service_account
      statements = [
        {
          Sid      = "RedshiftServerlessIamCredentials"
          Effect   = "Allow"
          Action   = ["redshift-serverless:GetCredentials", "redshift-serverless:GetWorkgroup"]
          Resource = [var.dbt.workgroup_arn]
        },
      ]
    }
  } : k => v if v != null }
}

resource "aws_iam_role" "this" {
  for_each             = local.identities
  name                 = "${var.name_prefix}-role-${each.key}"
  permissions_boundary = var.permissions_boundary_arn
  description          = "EKS Pod Identity role for ${each.value.namespace}/${each.value.service_account}"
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
          "aws:SourceAccount"                         = local.account_id
          "aws:RequestTag/eks-cluster-name"           = var.cluster_name
          "aws:RequestTag/kubernetes-namespace"       = each.value.namespace
          "aws:RequestTag/kubernetes-service-account" = each.value.service_account
        }
      }
    }]
  })
  tags = merge(var.tags, { Name = "${var.name_prefix}-role-${each.key}", service = "role" })
}

resource "aws_iam_role_policy" "this" {
  for_each = local.identities
  name     = "${var.name_prefix}-policy-${each.key}"
  role     = aws_iam_role.this[each.key].id
  policy   = jsonencode({ Version = "2012-10-17", Statement = each.value.statements })
}

resource "aws_eks_pod_identity_association" "this" {
  for_each        = local.identities
  cluster_name    = var.cluster_name
  namespace       = each.value.namespace
  service_account = each.value.service_account
  role_arn        = aws_iam_role.this[each.key].arn
  tags            = merge(var.tags, { Name = "${var.cluster_name}-pod-identity-${each.key}", service = "eks" })
  depends_on      = [aws_iam_role_policy.this]
}
