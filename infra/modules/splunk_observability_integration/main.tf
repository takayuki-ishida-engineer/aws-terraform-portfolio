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
  app_ns      = "${var.project}-app"
  data_ns     = "${var.project}-data"
  svc         = var.service.name
  env         = var.environment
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

locals {
  detectors = {
    error_pct = {
      name    = "[${local.env}] ${local.svc} error percentage"
      program = <<-EOT
        errors = data('service.request.count', filter=filter('sf_service', '${local.svc}') and filter('sf_environment', '${local.env}') and filter('sf_error', 'true'), rollup='sum').sum(over='5m')
        total = data('service.request.count', filter=filter('sf_service', '${local.svc}') and filter('sf_environment', '${local.env}'), rollup='sum').sum(over='5m')
        pct = (errors / total * 100).publish('error_pct')
        detect(when(pct > ${var.service.error_pct_warn}, '10m')).publish('warn')
        detect(when(pct > ${var.service.error_pct_crit}, '10m')).publish('crit')
      EOT
    }
    p90_latency = {
      name    = "[${local.env}] ${local.svc} p90 latency"
      program = <<-EOT
        p90 = data('service.request.duration.ns.p90', filter=filter('sf_service', '${local.svc}') and filter('sf_environment', '${local.env}')).max().publish('p90')
        detect(when(p90 > ${var.service.p90_latency_warn_s * 1000000000}, '10m')).publish('warn')
        detect(when(p90 > ${var.service.p90_latency_crit_s * 1000000000}, '10m')).publish('crit')
      EOT
    }
    restarts = {
      name    = "[${local.env}] ${local.app_ns} container restarts"
      program = <<-EOT
        r = data('k8s.container.restarts', filter=filter('k8s.namespace.name', '${local.app_ns}')).sum().delta().sum(over='10m').publish('restarts')
        detect(when(r > 1)).publish('warn')
        detect(when(r > 3)).publish('crit')
      EOT
    }
    dbt_failed = {
      name    = "[${local.env}] dbt job failed pods"
      program = <<-EOT
        f = data('k8s.job.failed_pods', filter=filter('k8s.namespace.name', '${local.data_ns}')).max().publish('failed')
        detect(when(f > 0)).publish('warn')
        detect(when(f > 0, '15m')).publish('crit')
      EOT
    }
  }
}

resource "signalfx_detector" "this" {
  for_each = local.detectors

  name         = each.value.name
  description  = "Managed by Terraform (${local.name_prefix})."
  program_text = each.value.program
  max_delay    = 60
  tags         = [local.env, "managed-terraform"]

  rule {
    description   = "warning threshold"
    severity      = "Warning"
    detect_label  = "warn"
    notifications = var.notifications
  }

  rule {
    description   = "critical threshold"
    severity      = "Critical"
    detect_label  = "crit"
    notifications = var.notifications
  }
}
