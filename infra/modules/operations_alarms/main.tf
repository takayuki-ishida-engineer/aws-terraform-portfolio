# Alarms of infra/catalog/alarm-catalog.json: metric alarms with a fixed limit or an expected
# range, metric filters, log anomaly detectors and one composite alarm per group.
#
#   member alarm     shows its state, tells nobody and is recorded only
#   composite alarm  the one signal of its group for people and for the intake
#   suppressor       an alarm that silences the actions of all groups during a maintenance.
#                    The state change still reaches the operations bus and is recorded.
#
# A group exists only when every resource name of the group is given.
#
# Cost factors: each alarm, three alarms worth for an expected range, log anomaly detection is
# free of charge, metric filters create custom metrics.
#
# Evidence: CloudWatch User Guide "Combining alarms", "Composite alarm action suppression",
# "Using CloudWatch anomaly detection"; CloudWatch Logs User Guide "Create alarms on log
# anomaly detectors" (metric AnomalyCount, dimensions LogAnomalyDetector and
# LogAnomalyPriority).

locals {
  prefix  = "${var.scope.project}-${var.scope.environment}"
  catalog = jsondecode(file("${path.module}/../../catalog/alarm-catalog.json")).groups
  needed = { for group, g in local.catalog : group => distinct(concat(
    flatten([for a in values(g.alarms) : values(try(a.dimensions, {}))]),
    [for f in values(try(g.log_filters, {})) : f.log_group],
    values(try(g.detectors, {})),
  )) }
  active  = { for group, g in local.catalog : group => g if length(setsubtract(local.needed[group], keys(var.resources))) == 0 }
  filters = merge([for group, g in local.active : { for name, f in try(g.log_filters, {}) : "${group}-${name}" => { log_group = var.resources[f.log_group], pattern = f.pattern } }]...)
  watched = merge([for group, g in local.active : { for name, key in try(g.detectors, {}) : name => var.resources[key] }]...)
  # One shape for the three sources of a member alarm.
  members = merge([for group, g in local.active : { for name, a in g.alarms : "${group}-${name}" => {
    group      = group
    namespace  = try(a.namespace, can(a.detector) ? "AWS/Logs" : "${local.prefix}/log-filters")
    metric     = try(a.metric, can(a.detector) ? "AnomalyCount" : "${group}-${try(a.log_filter, "")}")
    dimensions = can(a.detector) ? { LogAnomalyDetector = "${local.prefix}-anomaly-${try(a.detector, "")}", LogAnomalyPriority = "HIGH" } : { for dimension, key in try(a.dimensions, {}) : dimension => var.resources[key] }
    statistic  = a.statistic
    period     = a.period
    band       = try(a.band, null)
    limit      = try(a.above, a.below, null)
    below      = can(a.below)
    missing    = try(a.missing, "notBreaching")
  } }]...)
}

resource "aws_cloudwatch_log_metric_filter" "this" {
  for_each       = local.filters
  name           = "${local.prefix}-filter-${each.key}"
  log_group_name = each.value.log_group
  pattern        = each.value.pattern
  metric_transformation {
    name      = each.key
    namespace = "${local.prefix}/log-filters"
    value     = "1"
    unit      = "Count"
  }
}

resource "aws_cloudwatch_log_anomaly_detector" "this" {
  for_each                = local.watched
  detector_name           = "${local.prefix}-anomaly-${each.key}"
  log_group_arn_list      = [each.value]
  evaluation_frequency    = "FIFTEEN_MIN"
  anomaly_visibility_time = 21
  kms_key_id              = var.logs_key_arn
  enabled                 = var.enabled
  tags                    = { Name = "${local.prefix}-anomaly-${each.key}", service = "anomaly" }
}

resource "aws_cloudwatch_metric_alarm" "fixed" {
  for_each            = { for k, m in local.members : k => m if m.band == null }
  alarm_name          = "${local.prefix}-alarm-member-${each.key}"
  alarm_description   = "Member of the group ${each.value.group}. It tells nobody."
  namespace           = each.value.namespace
  metric_name         = each.value.metric
  dimensions          = each.value.dimensions
  statistic           = startswith(each.value.statistic, "p") ? null : each.value.statistic
  extended_statistic  = startswith(each.value.statistic, "p") ? each.value.statistic : null
  period              = each.value.period
  evaluation_periods  = 3
  datapoints_to_alarm = 2
  threshold           = each.value.limit
  comparison_operator = each.value.below ? "LessThanThreshold" : "GreaterThanThreshold"
  treat_missing_data  = each.value.missing
  actions_enabled     = false
  tags                = { Name = "${local.prefix}-alarm-member-${each.key}", service = "alarm" }
}

resource "aws_cloudwatch_metric_alarm" "expected" {
  for_each            = { for k, m in local.members : k => m if m.band != null }
  alarm_name          = "${local.prefix}-alarm-member-${each.key}"
  alarm_description   = "Member of the group ${each.value.group}: above the expected range. It tells nobody."
  evaluation_periods  = 3
  datapoints_to_alarm = 2
  comparison_operator = "GreaterThanUpperThreshold"
  threshold_metric_id = "expected"
  treat_missing_data  = each.value.missing
  actions_enabled     = false
  metric_query {
    id          = "expected"
    expression  = "ANOMALY_DETECTION_BAND(value, ${each.value.band})"
    label       = "Expected range"
    return_data = true
  }
  metric_query {
    id          = "value"
    return_data = true
    metric {
      namespace   = each.value.namespace
      metric_name = each.value.metric
      dimensions  = each.value.dimensions
      period      = each.value.period
      stat        = each.value.statistic
    }
  }
  tags = { Name = "${local.prefix}-alarm-member-${each.key}", service = "alarm" }
}

resource "aws_cloudwatch_composite_alarm" "group" {
  for_each          = local.active
  alarm_name        = "${local.prefix}-alarm-group-${each.key}"
  alarm_description = "${each.value.text} Runbook ${each.value.runbook}."
  alarm_rule        = join(" OR ", [for name in keys(each.value.alarms) : "ALARM(\"${local.prefix}-alarm-member-${each.key}-${name}\")"])
  actions_enabled   = var.enabled
  alarm_actions     = [var.topic_arn]
  ok_actions        = [var.topic_arn]
  dynamic "actions_suppressor" {
    for_each = var.suppressor_alarm_name == null ? [] : [var.suppressor_alarm_name]
    content {
      alarm            = actions_suppressor.value
      extension_period = 300
      wait_period      = 120
    }
  }
  tags       = { Name = "${local.prefix}-alarm-group-${each.key}", service = "alarm" }
  depends_on = [aws_cloudwatch_metric_alarm.fixed, aws_cloudwatch_metric_alarm.expected]
}
