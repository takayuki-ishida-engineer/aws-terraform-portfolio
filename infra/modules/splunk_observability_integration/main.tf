# =============================================================================
# Splunk Observability Cloud integration (pass 11): apm = splunk_observability_cloud.
#
# The provider issues the external integration (signalfx_aws_external_integration):
# it returns the Splunk AWS principal and the external ID, which the role trusts, so
# neither value is typed in here. The role action list is the subset, relevant to this
# portfolio, of the policy documented with that resource (registry docs, provider
# 9.37.0): CloudWatch, tags and the inventory reads of the synced services. No
# security-token (access key) integration is used.
#
# Detectors are SignalFlow programs on APM and Kubernetes metrics; the in-cluster
# collector is kubernetes/gitops/alternatives/apm/splunk-otel-values.template.yaml.
# The org access token stays in the operator environment (SFX_AUTH_TOKEN) and the
# ingest token in the collector's Kubernetes Secret.
# =============================================================================

locals {
  name_prefix = "${var.project}-${var.environment}"
}

resource "signalfx_aws_external_integration" "this" {
  name = local.name_prefix
}

module "role" {
  source = "../saas_integration_role"

  name_prefix = local.name_prefix
  purpose     = "splunkobs"
  vendor = {
    principal_arns = [signalfx_aws_external_integration.this.signalfx_aws_account]
    external_id    = signalfx_aws_external_integration.this.external_id
  }
  read_actions = [
    "cloudwatch:GetMetricData", "cloudwatch:ListMetrics", "tag:GetResources",
    "ec2:DescribeRegions", "ec2:DescribeTags", "ec2:DescribeNatGateways",
    "elasticloadbalancing:DescribeLoadBalancers", "elasticloadbalancing:DescribeTags", "elasticloadbalancing:DescribeTargetGroups",
    "apigateway:GET", "dynamodb:DescribeTable", "dynamodb:ListTables", "dynamodb:ListTagsOfResource",
    "lambda:ListFunctions", "lambda:ListTags", "lambda:GetAlias",
    "rds:DescribeDBInstances", "rds:DescribeDBClusters", "rds:ListTagsForResource",
    "kafka:DescribeCluster", "kafka:ListClusters", "eks:DescribeCluster", "eks:ListClusters",
    "iam:ListAccountAliases",
  ]
  tags = var.tags
}

resource "signalfx_aws_integration" "this" {
  enabled = true

  name                       = local.name_prefix
  integration_id             = signalfx_aws_external_integration.this.id
  external_id                = signalfx_aws_external_integration.this.external_id
  role_arn                   = module.role.role_arn
  regions                    = sort(tolist(var.aws_regions))
  poll_rate                  = var.poll_rate_seconds
  inactive_metrics_poll_rate = 1200
  import_cloud_watch         = true
  enable_aws_usage           = false
  enable_check_large_volume  = true

  # The vendor connection must depend on the complete role module, including
  # read and explicit-deny policies, not only its role ARN.
  depends_on = [module.role]

  dynamic "namespace_sync_rule" {
    for_each = sort(tolist(var.namespaces))
    content {
      namespace = namespace_sync_rule.value
    }
  }
}

module "config" {
  source = "../splunk_observability_config"

  project       = var.project
  environment   = var.environment
  service       = var.service
  notifications = var.notifications
}

moved {
  from = signalfx_detector.this
  to   = module.config.signalfx_detector.this
}
