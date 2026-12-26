# Pre-implementation (local branch asset): Technology Selection APM
# "cloudwatch_application_signals" (DEV default) and Container Insights through the
# Amazon CloudWatch Observability EKS add-on.
# Evidence (AWS docs, read 2026-12-11): add-on amazon-cloudwatch-observability,
# namespace amazon-cloudwatch, service account cloudwatch-agent, EKS Pod Identity
# supported from add-on version 3.1.0, CloudWatchAgentServerPolicy required,
# AWSXRayWriteOnlyAccess for Application Signals traces, and the documented
# configuration enabling application_signals (logs + traces) and
# enhanced_container_insights. configuration_values replaces the whole add-on
# configuration, so the module owns it completely.

locals {
  role_name = "${var.name_prefix}-role-cloudwatch-agent"
  agent_config = {
    logs = {
      metrics_collected = merge(
        var.application_signals ? { application_signals = {} } : {},
        { kubernetes = { enhanced_container_insights = var.enhanced_container_insights } },
      )
    }
    traces = var.application_signals ? { traces_collected = { application_signals = {} } } : null
  }
  configuration = {
    agent = merge(
      { config = { for k, v in local.agent_config : k => v if v != null } },
      var.agent_resources == null ? {} : { resources = var.agent_resources },
    )
    # The add-on would start to instrument every service by default. Only the selection
    # application_signals may do that, and only for Linux Pods.
    manager = { applicationSignals = { autoMonitor = { monitorAllServices = var.application_signals, languages = var.application_signals ? ["java"] : [], restartPods = false } } }
  }
  managed_policies = concat(["CloudWatchAgentServerPolicy"], var.application_signals ? ["AWSXRayWriteOnlyAccess"] : [])
}

resource "aws_iam_role" "agent" {
  name                 = local.role_name
  permissions_boundary = var.permissions_boundary_arn
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{ Effect = "Allow", Principal = { Service = "pods.eks.amazonaws.com" }, Action = ["sts:AssumeRole", "sts:TagSession"], Condition = { StringEquals = merge({
      "aws:RequestTag/eks-cluster-name"           = var.cluster_name
      "aws:RequestTag/kubernetes-namespace"       = "amazon-cloudwatch"
      "aws:RequestTag/kubernetes-service-account" = "cloudwatch-agent"
    }, var.permissions_boundary_arn == null ? {} : { "aws:SourceAccount" = split(":", var.permissions_boundary_arn)[4] }) } }]
  })
  tags = merge(var.tags, { Name = local.role_name, service = "role" })
}

resource "aws_iam_role_policy_attachment" "agent" {
  for_each   = toset(local.managed_policies)
  role       = aws_iam_role.agent.name
  policy_arn = "arn:aws:iam::aws:policy/${each.key}"
}

resource "aws_eks_addon" "this" {
  cluster_name                = var.cluster_name
  addon_name                  = "amazon-cloudwatch-observability"
  addon_version               = var.addon_version
  resolve_conflicts_on_create = "NONE"
  resolve_conflicts_on_update = "NONE"
  configuration_values        = jsonencode(local.configuration)
  preserve                    = false

  pod_identity_association {
    role_arn        = aws_iam_role.agent.arn
    service_account = "cloudwatch-agent"
  }

  tags       = merge(var.tags, { Name = "${var.cluster_name}-cloudwatch-observability", service = "eks" })
  depends_on = [aws_iam_role_policy_attachment.agent]
}
