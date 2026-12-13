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
# - Contact point and notification policy: SNS with the workspace credentials when a
#   topic is given (no access key).
# The provider authenticates with a service account token from the operator
# environment (GRAFANA_URL, GRAFANA_AUTH); no token is created here (the Grafana and
# Amazon Managed Grafana token resources would put it in state).
# =============================================================================

locals {
  name     = "${var.project}-${var.environment}"
  amp      = var.metrics_source.kind == "amp"
}

resource "grafana_data_source" "metrics" {
  name = "${local.name}-metrics"
  type = local.amp ? "grafana-amazonprometheus-datasource" : "prometheus"
  url  = var.metrics_source.url

  json_data_encoded = jsonencode(local.amp ? {
    httpMethod    = "POST"
    authType      = "default"
    defaultRegion = var.metrics_source.region
    } : {
    httpMethod = "POST"
  })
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
