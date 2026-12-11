# Pre-implementation (local branch asset). Technology Selection "Visualization":
# amazon_managed_grafana [ALT]. Used only when visualization = amazon_managed_grafana;
# the self-managed Grafana add-on stays the baseline.
#
# Private by construction: VPC configuration is required and network access control
# admits only the listed interface VPC endpoints. Customer-managed role with
# read/query permissions for the selected data sources only.

locals {
  names = {
    workspace = "${var.name_prefix}-grafana"
    role      = "${var.name_prefix}-role-grafana"
    policy    = "${var.name_prefix}-policy-grafana"
  }
  amp_enabled  = length(var.amp_workspace_arns) > 0
  data_sources = concat(local.amp_enabled ? ["PROMETHEUS"] : [], var.cloudwatch_read ? ["CLOUDWATCH"] : [])
}

resource "aws_iam_role" "workspace" {
  name = local.names.role
  assume_role_policy = jsonencode({ Version = "2012-10-17", Statement = [{
    Effect    = "Allow"
    Action    = "sts:AssumeRole"
    Principal = { Service = "grafana.amazonaws.com" }
    Condition = {
      StringEquals = { "aws:SourceAccount" = var.expected_scope.account_id }
      ArnLike      = { "aws:SourceArn" = "arn:aws:grafana:${var.expected_scope.region}:${var.expected_scope.account_id}:/workspaces/*" }
    }
  }] })
  tags = merge(var.tags, { Name = local.names.role, service = "role" })
}

resource "aws_iam_role_policy" "workspace" {
  count = length(local.data_sources) > 0 ? 1 : 0
  name  = local.names.policy
  role  = aws_iam_role.workspace.name
  policy = jsonencode({ Version = "2012-10-17", Statement = concat(
    local.amp_enabled ? [{
      Sid      = "QuerySelectedPrometheusWorkspaces"
      Effect   = "Allow"
      Action   = ["aps:DescribeWorkspace", "aps:QueryMetrics", "aps:GetSeries", "aps:GetLabels", "aps:GetMetricMetadata"]
      Resource = sort(tolist(var.amp_workspace_arns))
    }] : [],
    # CloudWatch metric and Logs Insights read APIs do not support resource-level
    # scoping for these actions; the statement is bounded to the Region.
    var.cloudwatch_read ? [{
      Sid    = "RegionalCloudWatchRead"
      Effect = "Allow"
      Action = ["cloudwatch:DescribeAlarms", "cloudwatch:DescribeAlarmsForMetric", "cloudwatch:DescribeAlarmHistory", "cloudwatch:ListMetrics", "cloudwatch:GetMetricData", "cloudwatch:GetInsightRuleReport",
      "logs:DescribeLogGroups", "logs:GetLogGroupFields", "logs:StartQuery", "logs:StopQuery", "logs:GetQueryResults", "logs:GetLogEvents", "ec2:DescribeRegions", "tag:GetResources"]
      Resource  = "*"
      Condition = { StringEquals = { "aws:RequestedRegion" = var.expected_scope.region } }
    }] : []
  ) })
}

resource "aws_grafana_workspace" "this" {
  name                     = local.names.workspace
  description              = "Amazon Managed Grafana (Technology Selection ALT)"
  account_access_type      = "CURRENT_ACCOUNT"
  authentication_providers = sort(tolist(var.authentication_providers))
  permission_type          = "CUSTOMER_MANAGED"
  role_arn                 = aws_iam_role.workspace.arn
  data_sources             = local.data_sources
  grafana_version          = var.grafana_version
  configuration            = jsonencode({ unifiedAlerting = { enabled = true }, plugins = { pluginAdminEnabled = false } })

  vpc_configuration {
    security_group_ids = sort(tolist(var.vpc_configuration.security_group_ids))
    subnet_ids         = sort(tolist(var.vpc_configuration.subnet_ids))
  }

  # Only the listed interface endpoints (com.amazonaws.<region>.grafana-workspace)
  # may reach the workspace URL; no public prefix list is allowed.
  network_access_control {
    prefix_list_ids = []
    vpce_ids        = sort(tolist(var.network_access_vpce_ids))
  }

  tags = merge(var.tags, { Name = local.names.workspace, service = "grafana" })
}
