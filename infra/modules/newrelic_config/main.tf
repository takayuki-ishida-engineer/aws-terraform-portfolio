locals {
  name_prefix = "${var.project}-${var.environment}"
  app_ns      = "${var.project}-app"
  data_ns     = "${var.project}-data"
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
