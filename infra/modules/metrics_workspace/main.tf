# Metrics store of PROD (Amazon Managed Service for Prometheus) and the identity of the
# trace collector. The fixture-only amp_workspace module stays unchanged.
#
#   workspace        written by the Prometheus of the cluster (amp_ingest_identity), read by
#                    Grafana (amp_query_identity); this module owns only the store
#   trace collector  sends to X-Ray in the AWS native profile. In the Datadog profile it
#                    needs no AWS right, so no role exists.
#
# Cost factors: ingested samples, stored days, queries; X-Ray traces.
#
# Evidence: Amazon Managed Service for Prometheus User Guide "Encryption at rest",
# "Configure your workspace"; X-Ray Developer Guide "Identity and access management"; EKS
# User Guide "EKS Pod Identity session tags".

locals {
  prefix    = "${var.scope.project}-${var.scope.environment}"
  log_group = "/aws/vendedlogs/prometheus/${local.prefix}"
}

resource "aws_cloudwatch_log_group" "workspace" {
  for_each          = var.workspace == null ? {} : { this = var.workspace }
  name              = local.log_group
  retention_in_days = 90
  kms_key_id        = each.value.logs_key_arn
  tags              = { Name = local.log_group, service = "logs" }
}

resource "aws_prometheus_workspace" "this" {
  for_each    = var.workspace == null ? {} : { this = var.workspace }
  alias       = "${local.prefix}-amp"
  kms_key_arn = each.value.data_key_arn
  logging_configuration {
    log_group_arn = "${aws_cloudwatch_log_group.workspace[each.key].arn}:*"
  }
  tags = { Name = "${local.prefix}-amp", service = "amp" }

  lifecycle {
    prevent_destroy = true
  }
}

resource "aws_prometheus_workspace_configuration" "this" {
  for_each                 = var.workspace == null ? {} : { this = var.workspace }
  workspace_id             = aws_prometheus_workspace.this[each.key].id
  retention_period_in_days = each.value.retention_days
}

resource "aws_iam_role" "traces" {
  for_each             = var.trace_collector == null ? {} : { this = var.trace_collector }
  name                 = "${local.prefix}-role-adot-collector"
  max_session_duration = 3600
  permissions_boundary = each.value.permissions_boundary_arn
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect    = "Allow"
      Action    = ["sts:AssumeRole", "sts:TagSession"]
      Principal = { Service = "pods.eks.amazonaws.com" }
      Condition = { StringEquals = {
        "aws:SourceAccount"                         = var.scope.account_id
        "aws:RequestTag/eks-cluster-name"           = each.value.cluster_name
        "aws:RequestTag/kubernetes-namespace"       = each.value.namespace
        "aws:RequestTag/kubernetes-service-account" = each.value.service_account
      } }
    }]
  })
  tags = { Name = "${local.prefix}-role-adot-collector", service = "role" }
}

# X-Ray has no resource types for these actions.
resource "aws_iam_role_policy" "traces" {
  for_each = aws_iam_role.traces
  name     = "${local.prefix}-policy-adot-collector"
  role     = each.value.id
  policy = jsonencode({
    Version   = "2012-10-17"
    Statement = [{ Sid = "SendTraces", Effect = "Allow", Action = ["xray:GetSamplingRules", "xray:GetSamplingStatisticSummaries", "xray:GetSamplingTargets", "xray:PutTelemetryRecords", "xray:PutTraceSegments"], Resource = "*" }]
  })
}

resource "aws_eks_pod_identity_association" "traces" {
  for_each        = var.trace_collector == null ? {} : { this = var.trace_collector }
  cluster_name    = each.value.cluster_name
  namespace       = each.value.namespace
  service_account = each.value.service_account
  role_arn        = aws_iam_role.traces[each.key].arn
  tags            = { Name = "${local.prefix}-pod-identity-adot-collector", service = "eks" }
  depends_on      = [aws_iam_role_policy.traces]
}
