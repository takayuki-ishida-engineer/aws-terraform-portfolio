# Pre-implementation (local branch asset): Technology Selection Metrics
# "amazon_managed_prometheus". The in-cluster Prometheus (kubernetes/addons/prometheus)
# keeps scraping and forwards samples to Amazon Managed Service for Prometheus with
# SigV4 remote_write.
# Evidence (AWS docs "Ingest Prometheus metrics to the workspace", read 2026-12-11):
# endpoint https://aps-workspaces.<region>.amazonaws.com/workspaces/<id>/api/v1/remote_write,
# sigv4.region, queue_config (max_samples_per_send 1000, max_shards 200, capacity 2500),
# and aps:RemoteWrite as the ingest action. The AWS guide uses IRSA; this module uses
# EKS Pod Identity (pods.eks.amazonaws.com trust), which the AWS SDK credential chain
# in Prometheus' SigV4 signer resolves through the container credentials provider.
# Residual: Pod Identity with the Prometheus signer is NOT_TESTED here.

locals {
  role_name   = "${var.name_prefix}-role-amp-ingest"
  policy_name = "${var.name_prefix}-policy-amp-ingest"
}

# The workspace itself stays owned by the Closed Draft module infra/modules/amp_workspace
# (output workspace_arn); this module only grants ingest to it.
locals {
  workspace_arn = var.workspace_arn
  workspace_id  = element(split("/", var.workspace_arn), 1)
  region        = split(":", var.workspace_arn)[3]
}

resource "aws_iam_role" "ingest" {
  name = local.role_name
  assume_role_policy = jsonencode({
    Version   = "2012-10-17"
    Statement = [{ Effect = "Allow", Principal = { Service = "pods.eks.amazonaws.com" }, Action = ["sts:AssumeRole", "sts:TagSession"] }]
  })
  tags = merge(var.tags, { Name = local.role_name, service = "role" })
}

resource "aws_iam_role_policy" "ingest" {
  name = local.policy_name
  role = aws_iam_role.ingest.name
  policy = jsonencode({
    Version   = "2012-10-17"
    Statement = [{ Sid = "RemoteWriteSelectedWorkspace", Effect = "Allow", Action = ["aps:RemoteWrite"], Resource = local.workspace_arn }]
  })
}

resource "aws_eks_pod_identity_association" "ingest" {
  for_each        = var.service_accounts
  cluster_name    = var.cluster_name
  namespace       = each.value.namespace
  service_account = each.value.name
  role_arn        = aws_iam_role.ingest.arn
  tags            = merge(var.tags, { Name = "${var.cluster_name}-pod-identity-amp-${each.key}", service = "eks" })
}
