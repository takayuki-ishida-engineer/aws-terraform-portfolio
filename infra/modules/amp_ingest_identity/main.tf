# Pre-implementation (local branch asset): Technology Selection Metrics
# "amazon_managed_prometheus". The in-cluster Prometheus (kubernetes/addons/prometheus)
# keeps scraping and forwards samples to Amazon Managed Service for Prometheus with
# SigV4 remote_write.
# Evidence (AWS docs "Ingest Prometheus metrics to the workspace", read 2026-12-11):
# endpoint https://aps-workspaces.<region>.amazonaws.com/workspaces/<id>/api/v1/remote_write,
# sigv4.region, queue_config (max_samples_per_send 1000, max_shards 200, capacity 2500),
# and aps:RemoteWrite as the ingest action. The AWS guide uses IRSA; this module uses
# EKS Pod Identity (pods.eks.amazonaws.com trust), which the AWS SDK credential chain
# in Prometheus' SigV4 signer must resolve through the container credentials provider.
# Residual: Pod Identity with the Prometheus signer is NOT_TESTED here.

locals {
  role_name   = "${var.name_prefix}-role-amp-ingest"
  policy_name = "${var.name_prefix}-policy-amp-ingest"
}

# The workspace itself stays owned by the Closed Draft module infra/modules/amp_workspace
# (output workspace_arn); this module only grants ingest to it.
locals {
  workspace_arn = var.workspace_arn
  workspace_id  = split("/", var.workspace_arn)[1]
  region        = var.expected_scope.region
  cluster_arn   = "arn:${var.expected_scope.partition}:eks:${var.expected_scope.region}:${var.expected_scope.account_id}:cluster/${var.cluster_name}"
}

resource "aws_iam_role" "ingest" {
  name                 = local.role_name
  permissions_boundary = var.permissions_boundary_arn
  max_session_duration = 3600
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      for key in sort(keys(var.service_accounts)) : {
        Effect    = "Allow"
        Principal = { Service = "pods.eks.amazonaws.com" }
        Action    = ["sts:AssumeRole", "sts:TagSession"]
        Condition = {
          StringEquals = {
            "aws:RequestTag/eks-cluster-arn"            = local.cluster_arn
            "aws:RequestTag/eks-cluster-name"           = var.cluster_name
            "aws:RequestTag/kubernetes-namespace"       = var.service_accounts[key].namespace
            "aws:RequestTag/kubernetes-service-account" = var.service_accounts[key].name
          }
        }
      }
    ]
  })
  tags = merge(var.tags, { Name = local.role_name, service = "role" })

  lifecycle {
    precondition {
      condition     = length(local.role_name) <= 64 && length(local.policy_name) <= 128
      error_message = "Generated ingest role and policy names must fit IAM length limits."
    }
  }
}

resource "aws_iam_role_policy" "ingest" {
  name = local.policy_name
  role = aws_iam_role.ingest.name
  policy = jsonencode({
    Version   = "2012-10-17"
    Statement = [{ Sid = "RemoteWriteSelectedWorkspace", Effect = "Allow", Action = ["aps:RemoteWrite"], Resource = var.workspace_arn }]
  })
}

resource "aws_eks_pod_identity_association" "ingest" {
  for_each             = var.service_accounts
  cluster_name         = var.cluster_name
  namespace            = each.value.namespace
  service_account      = each.value.name
  role_arn             = aws_iam_role.ingest.arn
  disable_session_tags = false
  depends_on           = [aws_iam_role_policy.ingest]
  tags                 = merge(var.tags, { Name = "${var.cluster_name}-pod-identity-amp-${each.key}", service = "eks" })
}
