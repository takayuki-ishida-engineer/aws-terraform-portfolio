# =============================================================================
# Dynatrace integration (pass 11): apm = dynatrace.
#
# AWS side: role-based access. dynatrace_aws_credentials names the role (a string,
# so there is no dependency cycle) and returns the Dynatrace-issued external ID
# (authentication_data.external_id, read-only), which the role trusts. No access-key
# credentials are used (secret_key would be a secret in state).
#
# Dynatrace side: the AWS connection (tagged resources only), a management zone that
# scopes this environment's entities, and an alerting profile for that zone. Problem
# notifications (PagerDuty, email, webhooks) need vendor keys and are attached to the
# alerting profile in Dynatrace. The provider reads DYNATRACE_ENV_URL and
# DYNATRACE_API_TOKEN (or OAuth / workload identity federation) from the operator
# environment; the in-cluster DynaKube is
# kubernetes/gitops/alternatives/apm/dynakube.template.yaml.
# =============================================================================

locals {
  name_prefix = "${var.project}-${var.environment}"
  role_name   = "${local.name_prefix}-role-dynatrace"
  app_ns      = "${var.project}-app"
  data_ns     = "${var.project}-data"
}

resource "dynatrace_aws_credentials" "this" {
  label               = local.name_prefix
  partition_type      = "AWS_DEFAULT"
  tagged_only         = var.tagged_only
  credentials_enabled = true
  remove_defaults     = false

  authentication_data {
    account_id = var.aws_account_id
    iam_role   = local.role_name
  }

  dynamic "tags_to_monitor" {
    for_each = var.tagged_only ? [var.project] : []
    content {
      name  = "project"
      value = tags_to_monitor.value
    }
  }
}

module "role" {
  source = "../saas_integration_role"

  name_prefix = local.name_prefix
  purpose     = "dynatrace"
  vendor = {
    principal_arns = var.dynatrace_principal_arns
    external_id    = dynatrace_aws_credentials.this.authentication_data[0].external_id
  }
  read_actions = [
    "cloudwatch:GetMetricData", "cloudwatch:GetMetricStatistics", "cloudwatch:ListMetrics",
    "tag:GetResources", "tag:GetTagKeys", "ec2:DescribeAvailabilityZones", "ec2:DescribeInstances", "ec2:DescribeRegions", "ec2:DescribeVolumes",
    "elasticloadbalancing:DescribeLoadBalancers", "elasticloadbalancing:DescribeTags", "elasticloadbalancing:DescribeInstanceHealth",
    "apigateway:GET", "dynamodb:ListTables", "dynamodb:ListTagsOfResource",
    "lambda:ListFunctions", "lambda:ListTags", "rds:DescribeDBInstances", "rds:DescribeEvents", "rds:ListTagsForResource",
    "iam:ListAccountAliases",
  ]
  tags = var.tags
}

resource "dynatrace_management_zone_v2" "this" {
  name        = local.name_prefix
  description = "Entities of ${local.name_prefix}: Kubernetes namespaces ${local.app_ns} and ${local.data_ns}, and AWS resources tagged project=${var.project}."

  rules {
    rule {
      type            = "SELECTOR"
      enabled         = true
      entity_selector = "type(\"CLOUD_APPLICATION_NAMESPACE\"),entityName.in(\"${local.app_ns}\",\"${local.data_ns}\")"
    }
    rule {
      type            = "SELECTOR"
      enabled         = true
      entity_selector = "type(\"SERVICE\"),toRelationships.runsOn(type(\"CLOUD_APPLICATION_NAMESPACE\"),entityName.in(\"${local.app_ns}\",\"${local.data_ns}\"))"
    }
  }
}

resource "dynatrace_alerting" "this" {
  name            = local.name_prefix
  management_zone = dynatrace_management_zone_v2.this.legacy_id

  rules {
    rule {
      severity_level   = "AVAILABILITY"
      delay_in_minutes = var.alerting.availability_delay
      include_mode     = "NONE"
    }
    rule {
      severity_level   = "ERRORS"
      delay_in_minutes = var.alerting.error_delay
      include_mode     = "NONE"
    }
    rule {
      severity_level   = "PERFORMANCE"
      delay_in_minutes = var.alerting.performance_delay
      include_mode     = "NONE"
    }
    rule {
      severity_level   = "RESOURCE_CONTENTION"
      delay_in_minutes = var.alerting.resource_delay
      include_mode     = "NONE"
    }
  }
}
