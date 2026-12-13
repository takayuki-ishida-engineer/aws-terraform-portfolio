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
# Metric collection mode is PULL (API polling). PUSH (CloudWatch metric streams)
# needs a Firehose delivery stream carrying the New Relic license key, a secret that
# would sit in the delivery stream configuration and Terraform state (Secrets Manager
# approach A forbids it), so it is not used.
#
# New Relic side: the linked account, polling integrations for the services the
# portfolio runs, one alert policy per environment and NRQL conditions. No license or
# user key is created or passed here: the provider reads NEW_RELIC_API_KEY and
# NEW_RELIC_ACCOUNT_ID from the operator environment, and the cluster license key
# stays in the Kubernetes Secret newrelic-license.
# =============================================================================

locals {
  name_prefix = "${var.project}-${var.environment}"
  app_ns      = "${var.project}-app"
  data_ns     = "${var.project}-data"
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

resource "newrelic_alert_policy" "this" {
  name                = local.name_prefix
  incident_preference = "PER_CONDITION"
}

locals {
  app = replace(var.service.app_name, "'", "")
  conditions = {
    error_pct = {
      name     = "${var.service.app_name} error percentage"
      query    = "SELECT percentage(count(*), WHERE error IS true) FROM Transaction WHERE appName = '${local.app}'"
      operator = "above"
      warn     = var.service.error_pct_warn
      crit     = var.service.error_pct_crit
    }
    p95_latency = {
      name     = "${var.service.app_name} p95 duration"
      query    = "SELECT percentile(duration, 95) FROM Transaction WHERE appName = '${local.app}'"
      operator = "above"
      warn     = var.service.p95_latency_warn_s
      crit     = var.service.p95_latency_crit_s
    }
    dbt_failed = {
      name     = "dbt job failed pods"
      query    = "SELECT max(failedPods) FROM K8sJobSample WHERE namespaceName = '${local.data_ns}'"
      operator = "above"
      warn     = null
      crit     = 0
    }
    restarts = {
      name     = "${var.service.app_name} container restarts"
      query    = "SELECT sum(restartCountDelta) FROM K8sContainerSample WHERE namespaceName = '${local.app_ns}'"
      operator = "above"
      warn     = null
      crit     = 3
    }
  }
}

resource "newrelic_nrql_alert_condition" "this" {
  for_each = local.conditions

  policy_id                    = newrelic_alert_policy.this.id
  type                         = "static"
  name                         = "[${var.environment}] ${each.value.name}"
  runbook_url                  = var.runbook_url
  enabled                      = true
  violation_time_limit_seconds = 86400
  aggregation_window           = 60
  aggregation_method           = "event_flow"
  aggregation_delay            = 120
  fill_option                  = "none"

  nrql {
    query = each.value.query
  }

  critical {
    operator              = each.value.operator
    threshold             = each.value.crit
    threshold_duration    = 600
    threshold_occurrences = "ALL"
  }

  dynamic "warning" {
    for_each = each.value.warn == null ? [] : [each.value.warn]
    content {
      operator              = each.value.operator
      threshold             = warning.value
      threshold_duration    = 600
      threshold_occurrences = "ALL"
    }
  }
}
