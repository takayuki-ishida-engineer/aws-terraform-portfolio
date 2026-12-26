# =============================================================================
# New Relic integration (pass 11): apm = new_relic.
#
# AWS side: trust only reviewed tenant principals with the New Relic account
# ID as external ID. The role uses its own read-only list (CloudWatch, tags and the inventory reads of the
# polled services) plus the shared data-plane deny, instead of ReadOnlyAccess, which
# would include object and item reads.
#
# O-24 uses a separate PUSH link and primary Metric Streams delivery.
# PULL covers only complementary VPC inventory. No license or
# user key is created or passed here: the provider reads NEW_RELIC_API_KEY and
# NEW_RELIC_ACCOUNT_ID from the operator environment, and the cluster license key
# stays in the Kubernetes Secret newrelic-license.
# =============================================================================

locals {
  name_prefix = "${var.project}-${var.environment}"
  regions     = sort(tolist(var.aws_regions))
  interval    = var.polling_interval_seconds
}

module "role" {
  source = "../saas_integration_role"

  name_prefix = local.name_prefix
  purpose     = "newrelic"
  vendor = {
    principal_arns = var.newrelic_principal_arns
    external_id    = var.newrelic_account_id
  }
  read_actions = [
    "config:BatchGetResourceConfig", "config:ListDiscoveredResources",
    "ec2:DescribeInternetGateways", "ec2:DescribeVpcEndpoints", "ec2:DescribeSubnets",
    "ec2:DescribeNetworkAcls", "ec2:DescribeVpcAttribute", "ec2:DescribeRouteTables",
    "ec2:DescribeSecurityGroups", "ec2:DescribeVpcPeeringConnections", "ec2:DescribeNetworkInterfaces",
    "cloudwatch:GetMetricData", "cloudwatch:GetMetricStatistics", "cloudwatch:ListMetrics",
    "tag:GetResources", "ec2:DescribeRegions", "ec2:DescribeVpcs", "ec2:DescribeNatGateways",
    "elasticloadbalancing:DescribeLoadBalancers", "elasticloadbalancing:DescribeTargetGroups", "elasticloadbalancing:DescribeTags",
    "apigateway:GET", "dynamodb:DescribeTable", "dynamodb:ListTables", "dynamodb:ListTagsOfResource",
    "lambda:ListFunctions", "lambda:ListTags", "lambda:GetAccountSettings",
    "rds:DescribeDBInstances", "rds:DescribeDBClusters", "rds:ListTagsForResource",
    "kafka:ListClusters", "kafka:DescribeCluster", "kafka:ListNodes",
  ]
  tags = var.tags
}

resource "newrelic_cloud_aws_link_account" "this" {
  name                   = local.name_prefix
  arn                    = module.role.role_arn
  metric_collection_mode = "PULL"

  # Account linking requires the AWS-side role and its permissions to be set up.
  depends_on = [module.role]
}

resource "newrelic_cloud_aws_integrations" "this" {
  linked_account_id = newrelic_cloud_aws_link_account.this.id

  vpc {
    metrics_polling_interval = local.interval
    aws_regions              = local.regions
    fetch_nat_gateway        = false
    fetch_vpn                = false
  }
}

resource "newrelic_cloud_aws_link_account" "push" {
  name                   = "${local.name_prefix}-streams"
  arn                    = module.role.role_arn
  account_id             = tonumber(var.newrelic_account_id)
  metric_collection_mode = "PUSH"

  depends_on = [module.role]
}

module "metric_stream" {
  source = "../newrelic_metric_stream"

  name_prefix = local.name_prefix
  expected_scope = {
    account_id = var.metric_stream.account_id
    region     = var.metric_stream.region
  }
  newrelic_region            = var.metric_stream.newrelic_region
  include_filters            = var.metric_stream.include_filters
  backup_bucket_arn          = var.metric_stream.backup_bucket_arn
  kms_key_arn                = var.metric_stream.kms_key_arn
  license_secret_arn         = var.metric_stream.license_secret_arn
  license_secret_kms_key_arn = var.metric_stream.license_secret_kms_key_arn
  tags                       = var.tags
}

module "config" {
  source = "../newrelic_config"

  project     = var.project
  environment = var.environment
  service     = var.service
  runbook_url = var.runbook_url
}

moved {
  from = newrelic_alert_policy.this
  to   = module.config.newrelic_alert_policy.this
}
moved {
  from = newrelic_nrql_alert_condition.this
  to   = module.config.newrelic_nrql_alert_condition.this
}
