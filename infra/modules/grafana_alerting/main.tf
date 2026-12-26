# =============================================================================
# Grafana dashboards-as-code foundation and alerting (pass 11): visualization =
# self_managed_grafana or amazon_managed_grafana, metrics_storage = AMP or
# self-managed Prometheus.
#
# - Data source: AMP through the grafana-amazonprometheus-datasource plugin with the
#   workspace's default AWS credentials (Amazon Managed Grafana workspace role, SigV4),
#   or the in-cluster Prometheus. No basic-auth password or key is stored.
# - Folder and a Grafana-managed rule group on Istio standard metrics
#   (istio_requests_total, istio_request_duration_milliseconds_bucket), which every
#   meshed workload exposes, so the rules need no application-specific metric.
# - SNS resources remain gated pending authorization. Provider authentication
#   stays outside Terraform through GRAFANA_AUTH.
# =============================================================================

locals {
  name = "${var.project}-${var.environment}"
  amp  = var.metrics_storage == "amazon_managed_prometheus"
}

resource "grafana_data_source" "metrics" {
  name = "${local.name}-metrics"
  type = local.amp ? "grafana-amazonprometheus-datasource" : "prometheus"
  url  = local.amp ? trimsuffix(var.metrics_source.url, "/") : var.metrics_source.url

  json_data_encoded = jsonencode(local.amp ? {
    httpMethod    = "POST"
    authType      = "default"
    defaultRegion = var.expected_scope.region
    } : {
    httpMethod = "POST"
  })

  lifecycle {
    precondition {
      condition     = local.amp || var.visualization == "self_managed_grafana"
      error_message = "BLOCKED_PRIVATE_PROMETHEUS_ROUTE: managed Grafana requires AMP."
    }
    precondition {
      condition = try(
        var.metrics_storage == "amazon_managed_prometheus" ? (
          var.metrics_source.kind == "amp" &&
          var.metrics_source.region == var.expected_scope.region &&
          can(regex("^arn:aws:aps:${var.expected_scope.region}:${var.expected_scope.account_id}:workspace/ws-[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$", var.metrics_source.workspace_arn)) &&
          trimsuffix(var.metrics_source.url, "/") == "https://aps-workspaces.${var.expected_scope.region}.amazonaws.com/workspaces/${split("/", var.metrics_source.workspace_arn)[1]}"
          ) : (
          var.metrics_storage == "self_managed_prometheus" &&
          var.visualization == "self_managed_grafana" &&
          var.metrics_source.kind == "in_cluster" && var.metrics_source.region == null && var.metrics_source.workspace_arn == null &&
          can(regex("^https?://[a-z0-9]([-a-z0-9]{0,61}[a-z0-9])?[.][a-z0-9]([-a-z0-9]{0,61}[a-z0-9])?[.]svc([.]cluster[.]local)?:[0-9]{1,5}$", var.metrics_source.url)) &&
          tonumber(split(":", var.metrics_source.url)[2]) >= 1 && tonumber(split(":", var.metrics_source.url)[2]) <= 65535
        ), false
      )
      error_message = "Metrics source must match the selected backend, exact AMP scope and query URL or approved in-cluster Service syntax."
    }
  }
}

resource "grafana_contact_point" "sns" {
  count = var.sns_topic_arn == null ? 0 : 1
  name  = "${local.name}-sns"

  sns {
    topic          = var.sns_topic_arn
    auth_provider  = "default"
    message_format = "json"
  }
}

resource "grafana_notification_policy" "this" {
  count           = var.sns_topic_arn == null ? 0 : 1
  contact_point   = grafana_contact_point.sns[0].name
  group_by        = ["alertname", "environment"]
  group_wait      = "30s"
  group_interval  = "5m"
  repeat_interval = "4h"
}

module "config" {
  source      = "../grafana_slo_config"
  project     = var.project
  environment = var.environment
  thresholds  = var.thresholds
  metrics_datasource = {
    uid  = grafana_data_source.metrics.uid
    type = grafana_data_source.metrics.type
  }
}
moved {
  from = grafana_folder.this
  to   = module.config.grafana_folder.this
}
moved {
  from = grafana_dashboard.application_slo
  to   = module.config.grafana_dashboard.application_slo
}
moved {
  from = grafana_rule_group.this
  to   = module.config.grafana_rule_group.this
}
