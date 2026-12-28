# Signals and investigation queries from logs that no managed detector evaluates for this
# project: names of attack frameworks, bursts of denied calls, blocked DNS names,
# firewall alerts and blocked web requests. Each alarm name starts with
# <prefix>-alarm-sec-, which the security event rules bring to the response intake.
#
# A name match is a lead for a person. It never starts a containment (see decide.py).
# Limits: metric filters see only new log lines, and a log group sees only its own
# account. Longer history is read through Security Lake and the warehouse.
#
# Evidence: CloudWatch Logs User Guide "Filter pattern syntax"; Route 53 Developer Guide
# "Values that appear in Resolver query logs"; Network Firewall Developer Guide
# "Contents of an AWS Network Firewall log"; the AWS article named in
# infra/catalog/threat-names.json.

locals {
  prefix    = "${var.scope.project}-${var.scope.environment}"
  namespace = "${local.prefix}/security"
  names     = jsondecode(file("${path.module}/../../catalog/threat-names.json"))

  # JSON filter patterns are case-sensitive, so the documented spellings are listed.
  spelled = distinct(flatten([for w in local.names.user_agent_words : [w, upper(w), title(w)]]))
  name_filter = join(" || ", concat(
    [for w in concat(local.spelled, ["ARTeX"]) : "($.userAgent = \"*${w}*\")"],
    [for p in local.names.name_prefixes : "($.requestParameters.roleSessionName = \"${p}*\")"],
    [for pair in setproduct(["userName", "roleName", "functionName", "groupName", "keyName", "name"], local.names.name_prefixes) : "($.requestParameters.${pair[0]} = \"${pair[1]}*\")"],
  ))

  filters = {
    framework-name = { group = var.trail_log_group_name, pattern = "{ ${local.name_filter} }" }
    denied-calls   = { group = var.trail_log_group_name, pattern = "{ ($.errorCode = \"*AccessDenied*\") || ($.errorCode = \"*UnauthorizedOperation\") }" }
    dns-blocked    = { group = var.query_log_group_name, pattern = "{ $.firewall_rule_action = \"BLOCK\" }" }
    dns-suspicious = { group = var.query_log_group_name, pattern = "{ $.firewall_rule_action = \"ALERT\" }" }
    firewall-alert = { group = var.firewall_alert_log_group_name, pattern = "{ $.event.alert.action = \"blocked\" }" }
  }
  alarms = {
    framework-name = { threshold = 0, period = 300, periods = 1 }
    denied-calls   = { threshold = var.thresholds.denied_calls, period = 300, periods = 1 }
    dns-blocked    = { threshold = var.thresholds.dns_blocked, period = 300, periods = 1 }
    dns-suspicious = { threshold = 0, period = 300, periods = 1 }
    firewall-alert = { threshold = var.thresholds.firewall_alerts, period = 300, periods = 1 }
  }

  queries = {
    session-timeline  = { groups = [var.trail_log_group_name], file = "session-timeline" }
    framework-names   = { groups = [var.trail_log_group_name], file = "framework-names" }
    created-resources = { groups = [var.trail_log_group_name], file = "created-resources" }
    secret-reads      = { groups = [var.trail_log_group_name], file = "secret-reads" }
    lasting-access    = { groups = [var.trail_log_group_name], file = "lasting-access" }
    instance-names    = { groups = [var.query_log_group_name], file = "instance-names" }
  }
}

resource "aws_cloudwatch_log_metric_filter" "this" {
  for_each       = local.filters
  name           = "${local.prefix}-filter-sec-${each.key}"
  log_group_name = each.value.group
  pattern        = each.value.pattern
  metric_transformation {
    name          = each.key
    namespace     = local.namespace
    value         = "1"
    default_value = "0"
  }

  lifecycle {
    precondition {
      condition     = length(each.value.pattern) <= 1024
      error_message = "A filter pattern holds at most 1,024 characters."
    }
  }
}

resource "aws_cloudwatch_metric_alarm" "logs" {
  for_each            = local.alarms
  alarm_name          = "${local.prefix}-alarm-sec-${each.key}"
  alarm_description   = "Security log signal: ${each.key}. A lead for people; see the response plan."
  namespace           = local.namespace
  metric_name         = aws_cloudwatch_log_metric_filter.this[each.key].metric_transformation[0].name
  statistic           = "Sum"
  period              = each.value.period
  evaluation_periods  = each.value.periods
  threshold           = each.value.threshold
  comparison_operator = "GreaterThanThreshold"
  treat_missing_data  = "notBreaching"
  tags                = { Name = "${local.prefix}-alarm-sec-${each.key}", service = "alarm" }
}

# Blocked web requests compared with the usual band of the same web ACL.
resource "aws_cloudwatch_metric_alarm" "web" {
  for_each            = var.web_acls
  alarm_name          = "${local.prefix}-alarm-sec-web-${each.key}"
  alarm_description   = "Unusually many blocked requests at the ${each.key} entrance."
  comparison_operator = "GreaterThanUpperThreshold"
  evaluation_periods  = 3
  datapoints_to_alarm = 2
  threshold_metric_id = "band"
  treat_missing_data  = "notBreaching"

  metric_query {
    id          = "blocked"
    return_data = true
    metric {
      namespace   = "AWS/WAFV2"
      metric_name = "BlockedRequests"
      stat        = "Sum"
      period      = 300
      dimensions  = { WebACL = each.value.name, Rule = "ALL", Region = var.scope.region }
    }
  }
  metric_query {
    id          = "band"
    expression  = "ANOMALY_DETECTION_BAND(blocked, 3)"
    label       = "Usual range"
    return_data = true
  }
  tags = { Name = "${local.prefix}-alarm-sec-web-${each.key}", service = "alarm" }
}

resource "aws_cloudwatch_query_definition" "this" {
  for_each        = local.queries
  name            = "${local.prefix}/security/${each.key}"
  log_group_names = each.value.groups
  query_string    = templatefile("${path.module}/queries/${each.value.file}.txt", { name = join("|", local.names.name_prefixes) })
}
