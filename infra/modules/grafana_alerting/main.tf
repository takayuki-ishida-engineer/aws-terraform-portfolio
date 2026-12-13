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
  workload = "${var.project}-sample-api"
  ns       = "${var.project}-app"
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

resource "grafana_folder" "this" {
  title = local.name
}

locals {
  rules = {
    error_ratio = {
      name = "${local.workload} 5xx ratio"
      expr = "sum(rate(istio_requests_total{reporter=\"destination\",destination_workload=\"${local.workload}\",destination_workload_namespace=\"${local.ns}\",response_code=~\"5..\"}[5m])) / sum(rate(istio_requests_total{reporter=\"destination\",destination_workload=\"${local.workload}\",destination_workload_namespace=\"${local.ns}\"}[5m]))"
      gt   = var.thresholds.error_ratio
    }
    p95_latency = {
      name = "${local.workload} p95 latency"
      expr = "histogram_quantile(0.95, sum by (le) (rate(istio_request_duration_milliseconds_bucket{reporter=\"destination\",destination_workload=\"${local.workload}\",destination_workload_namespace=\"${local.ns}\"}[5m])))"
      gt   = var.thresholds.p95_latency_ms
    }
  }
}

locals {
  slo_dashboard_panels = [
    { title = "HTTP 5xx ratio", key = "error_ratio", unit = "percentunit", y = 0 },
    { title = "HTTP p95 latency", key = "p95_latency", unit = "ms", y = 9 }
  ]
  slo_dashboard_datasource = {
    type = grafana_data_source.metrics.type
    uid  = grafana_data_source.metrics.uid
  }
}

resource "grafana_dashboard" "application_slo" {
  folder    = grafana_folder.this.uid
  overwrite = false
  config_json = jsonencode({
    uid           = "slo-${substr(sha256("${local.name}/application-slo"), 0, 32)}"
    title         = "${local.name} application SLO"
    schemaVersion = 39
    editable      = false
    tags          = [var.project, var.environment, "managed:terraform", "application-slo"]
    time          = { from = "now-6h", to = "now" }
    panels = [for idx, panel in local.slo_dashboard_panels : {
      id         = idx + 1
      title      = panel.title
      type       = "timeseries"
      datasource = local.slo_dashboard_datasource
      gridPos    = { h = 9, w = 24, x = 0, y = panel.y }
      fieldConfig = {
        defaults = { unit = panel.unit }
        overrides = []
      }
      targets = [{
        refId      = "A"
        datasource = local.slo_dashboard_datasource
        expr       = local.rules[panel.key].expr
        range      = true
        instant    = false
      }]
    }]
  })
}

resource "grafana_rule_group" "this" {
  name             = "${local.name}-application"
  folder_uid       = grafana_folder.this.uid
  interval_seconds = 60

  dynamic "rule" {
    for_each = local.rules
    content {
      name           = rule.value.name
      for            = var.thresholds.for_duration
      condition      = "C"
      no_data_state  = "OK"
      exec_err_state = "Error"
      labels = {
        project     = var.project
        environment = var.environment
        severity    = "critical"
      }
      annotations = {
        summary = "${rule.value.name} above threshold in ${var.environment}"
      }

      data {
        ref_id         = "A"
        datasource_uid = grafana_data_source.metrics.uid
        relative_time_range {
          from = 600
          to   = 0
        }
        model = jsonencode({ refId = "A", expr = rule.value.expr, instant = true })
      }

      data {
        ref_id         = "B"
        datasource_uid = "__expr__"
        relative_time_range {
          from = 0
          to   = 0
        }
        model = jsonencode({ refId = "B", type = "reduce", expression = "A", reducer = "last" })
      }

      data {
        ref_id         = "C"
        datasource_uid = "__expr__"
        relative_time_range {
          from = 0
          to   = 0
        }
        model = jsonencode({ refId = "C", type = "threshold", expression = "B", conditions = [{ evaluator = { type = "gt", params = [rule.value.gt] } }] })
      }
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
