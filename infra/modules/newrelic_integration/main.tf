# =============================================================================
# New Relic integration (pass 11): apm = new_relic.
#
# AWS side: a read role trusted by the New Relic AWS account 754728514883 with the
# New Relic account ID as external ID. Both values come from the New Relic
# documentation (connect AWS to New Relic infrastructure monitoring, read 2026-12-12).
# That page offers the AWS ReadOnlyAccess managed policy "or your own"; the role here
# uses its own read-only list (CloudWatch, tags and the inventory reads of the
# polled services) plus the shared data-plane deny, instead of ReadOnlyAccess, which
# would include object and item reads.
#
# PULL remains the current candidate until Batch 06 implements O-24:
# primary Metric Streams with Secrets Manager runtime authentication
# and complementary polling without duplicate collection.
#
# New Relic side: the linked account, polling integrations for the services the
# portfolio runs, one alert policy per environment and NRQL conditions. No license or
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
    principal_arns = ["arn:aws:iam::754728514883:root"]
    external_id    = var.newrelic_account_id
  }
  read_actions = [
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

  alb {
    metrics_polling_interval = local.interval
    aws_regions              = local.regions
  }
  api_gateway {
    metrics_polling_interval = local.interval
    aws_regions              = local.regions
  }
  dynamodb {
    metrics_polling_interval = local.interval
    aws_regions              = local.regions
  }
  lambda {
    metrics_polling_interval = local.interval
    aws_regions              = local.regions
  }
  rds {
    metrics_polling_interval = local.interval
    aws_regions              = local.regions
  }
  aws_msk {
    metrics_polling_interval = local.interval
    aws_regions              = local.regions
  }
  vpc {
    metrics_polling_interval = local.interval
    aws_regions              = local.regions
    fetch_nat_gateway        = true
    fetch_vpn                = false
  }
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
