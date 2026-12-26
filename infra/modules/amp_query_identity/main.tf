locals {
  name_prefix  = "${var.expected_scope.project}-${var.expected_scope.environment}"
  cluster_arn  = "arn:${var.expected_scope.partition}:eks:${var.expected_scope.region}:${var.expected_scope.account_id}:cluster/${var.cluster_name}"
  role_name    = "${local.name_prefix}-role-amp-query"
  policy_name  = "${local.name_prefix}-policy-amp-query"
  workspace_id = split("/", var.workspace_arn)[1]
  query_url    = "https://aps-workspaces.${var.expected_scope.region}.amazonaws.com/workspaces/${local.workspace_id}"
}

resource "aws_iam_role" "query" {
  name                 = local.role_name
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
          "aws:RequestTag/kubernetes-namespace"       = var.namespace
          "aws:RequestTag/kubernetes-service-account" = var.service_account
        }
      }
    }]
  })
  tags = merge(var.tags, { Name = local.role_name, service = "role" })

  lifecycle {
    precondition {
      condition     = length(local.role_name) <= 64 && length(local.policy_name) <= 128
      error_message = "Generated query role and policy names must fit IAM length limits."
    }
  }
}

resource "aws_iam_role_policy" "query" {
  name = local.policy_name
  role = aws_iam_role.query.id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Sid      = "QuerySelectedWorkspace"
      Effect   = "Allow"
      Action   = ["aps:QueryMetrics", "aps:GetSeries", "aps:GetLabels", "aps:GetMetricMetadata"]
      Resource = var.workspace_arn
    }]
  })
}

resource "aws_eks_pod_identity_association" "query" {
  cluster_name         = var.cluster_name
  namespace            = var.namespace
  service_account      = var.service_account
  role_arn             = aws_iam_role.query.arn
  disable_session_tags = false
  tags                 = merge(var.tags, { Name = "${var.cluster_name}-pod-identity-amp-query", service = "eks" })
  depends_on           = [aws_iam_role_policy.query]
}
