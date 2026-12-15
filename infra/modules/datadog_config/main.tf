locals {
  name_prefix = "${var.project}-${var.environment}"
  env_tag     = "env:${var.environment}"
  notify      = join(" ", var.notify)
  svc         = var.service == null ? "" : var.service.name
  span        = var.service == null ? "" : var.service.span
  app_ns      = "${var.project}-app"
  data_ns     = "${var.project}-data"
  mon_tags    = [local.env_tag, "service:${local.svc}", "managed:terraform"]
}

resource "datadog_logs_index" "this" {
  count = var.logs_index_enabled ? 1 : 0

  name                                     = "${local.name_prefix}-main"
  retention_days                           = var.logs.retention_days
  daily_limit                              = var.logs.daily_limit
  daily_limit_warning_threshold_percentage = var.logs.warning_threshold

  filter {
    query = local.env_tag
  }

  # Debug logs are sampled out (they are rarely needed once a release is stable and
  # dominate volume); error and warning logs are always kept.
  exclusion_filter {
    name       = "sample-debug"
    is_enabled = true
    filter {
      query       = "status:debug"
      sample_rate = var.logs.exclusion_debug_hit
    }
  }

  tags = [local.env_tag]
}

resource "datadog_monitor" "error_ratio" {
  count = var.apm_enabled ? 1 : 0

  name    = "[${var.environment}] ${local.svc} error ratio"
  type    = "query alert"
  query   = "sum(last_10m):sum:trace.${local.span}.errors{service:${local.svc},${local.env_tag}}.as_count() / sum:trace.${local.span}.hits{service:${local.svc},${local.env_tag}}.as_count() > ${var.service.error_ratio_crit}"
  message = "Error ratio of ${local.svc} in ${var.environment} is above its threshold. Runbook: docs/operations (R11 rollback). ${local.notify}"

  monitor_thresholds {
    warning  = var.service.error_ratio_warn
    critical = var.service.error_ratio_crit
  }

  require_full_window = false
  on_missing_data     = "default"
  renotify_interval   = 60
  priority            = "2"
  tags                = local.mon_tags
}

resource "datadog_monitor" "p95_latency" {
  count = var.apm_enabled ? 1 : 0

  name    = "[${var.environment}] ${local.svc} p95 latency"
  type    = "query alert"
  query   = "percentile(last_10m):p95:trace.${local.span}{service:${local.svc},${local.env_tag}} > ${var.service.p95_latency_crit_s}"
  message = "p95 latency of ${local.svc} in ${var.environment} is above its threshold. ${local.notify}"

  monitor_thresholds {
    warning  = var.service.p95_latency_warn_s
    critical = var.service.p95_latency_crit_s
  }

  require_full_window = false
  renotify_interval   = 60
  priority            = "3"
  tags                = local.mon_tags
}

resource "datadog_monitor" "dbt_job_failed" {
  count = var.apm_enabled ? 1 : 0

  name    = "[${var.environment}] dbt job failed"
  type    = "query alert"
  query   = "max(last_15m):sum:kubernetes_state.job.failed{kube_namespace:${local.data_ns},${local.env_tag}} > 0"
  message = "A dbt Job failed in ${local.data_ns}. Check the CronJob logs and the release lock. ${local.notify}"

  monitor_thresholds {
    critical = 0
  }

  require_full_window = false
  priority            = "3"
  tags                = [local.env_tag, "service:dbt", "managed:terraform"]
}

resource "datadog_monitor" "crash_loop" {
  count = var.apm_enabled ? 1 : 0

  name    = "[${var.environment}] ${local.svc} container restarts"
  type    = "query alert"
  query   = "change(sum(last_10m),last_10m):sum:kubernetes.containers.restarts{kube_namespace:${local.app_ns},${local.env_tag}} > 3"
  message = "Containers in ${local.app_ns} are restarting repeatedly. ${local.notify}"

  monitor_thresholds {
    critical = 3
  }

  require_full_window = false
  priority            = "2"
  tags                = local.mon_tags
}

resource "datadog_security_monitoring_rule" "this" {
  for_each = var.security_rules

  name    = each.value.name
  message = each.value.message
  enabled = each.value.enabled
  type    = "log_detection"

  query {
    name            = "events"
    query           = each.value.query
    aggregation     = "count"
    data_source     = "logs"
    group_by_fields = each.value.group_by_fields
  }

  case {
    status        = each.value.status
    condition     = "events > 0"
    notifications = var.notify
  }

  options {
    evaluation_window   = 300
    keep_alive          = 3600
    max_signal_duration = 86400
  }

  tags = each.value.tags
}
