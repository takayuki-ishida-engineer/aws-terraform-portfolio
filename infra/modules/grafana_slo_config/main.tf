locals {
  name     = "${var.project}-${var.environment}"
  workload = "${var.project}-sample-api"
  ns       = "${var.project}-app"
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
    type = var.metrics_datasource.type
    uid  = var.metrics_datasource.uid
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
        defaults  = { unit = panel.unit }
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
        datasource_uid = var.metrics_datasource.uid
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
