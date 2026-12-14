# =============================================================================
# Splunk platform configuration (pass 11): log_analytics = splunk and
# siem = splunk_enterprise_security.
#
# Logs reach Splunk through the HTTP Event Collector from the Firehose forwarder
# (infra/modules/log_stream_forwarder, destination splunk). The HEC token is created
# in Splunk and registered in Secrets Manager by the operator: a Terraform-managed
# splunk_inputs_http_event_collector would put the token in state, which Secrets
# Manager approach A forbids. This module manages what holds no secret: indexes with
# retention and size bounds, a least-privilege analyst role and, optionally, CloudTrail
# alert searches.
# =============================================================================

locals {
  base = replace("${var.project}_${var.environment}", "-", "_")
  day  = 86400
  indexes = { for purpose, settings in {
    logs     = { name = "${local.base}_logs", days = var.retention_days.logs }
    security = { name = "${local.base}_security", days = var.retention_days.security }
  } : purpose => settings if (purpose == "logs" ? var.logs_enabled : var.security_index_enabled) }
}

resource "splunk_indexes" "this" {
  for_each = local.indexes

  name                       = each.value.name
  datatype                   = "event"
  frozen_time_period_in_secs = each.value.days * local.day
  max_total_data_size_mb     = var.max_index_size_mb
}

resource "splunk_authorization_roles" "analyst" {
  name                   = "${local.base}_analyst"
  # Do not inherit the built-in user role: inherited indexes and capabilities
  # may broaden the effective permissions beyond the portfolio indexes.
  imported_roles = []
  capabilities   = ["search"]
  search_indexes_allowed = [for i in splunk_indexes.this : i.name]
  search_indexes_default = [splunk_indexes.this[var.logs_enabled ? "logs" : "security"].name]
  search_jobs_quota      = 3
  search_disk_quota      = 500
  search_time_win        = 30 * local.day
}

locals {
  security_index = try(splunk_indexes.this["security"].name, null)
  detections = var.security_detections && var.security_index_enabled ? {
    root_usage   = "index=${local.security_index} sourcetype=aws:cloudtrail userIdentity.type=Root eventName!=ConsoleLogin"
    trail_tamper = "index=${local.security_index} sourcetype=aws:cloudtrail eventName IN (StopLogging, DeleteTrail, UpdateTrail)"
    kms_deletion = "index=${local.security_index} sourcetype=aws:cloudtrail eventName=ScheduleKeyDeletion"
  } : {}
}

resource "splunk_saved_searches" "detection" {
  for_each = local.detections

  name                   = "${local.base}_${each.key}"
  search                 = each.value
  description            = "CloudTrail detection for ${var.project}-${var.environment} (Terraform managed)"
  is_scheduled           = true
  cron_schedule          = "*/5 * * * *"
  dispatch_earliest_time = "-15m"
  dispatch_latest_time   = "now"
  alert_type             = "number of events"
  alert_comparator       = "greater than"
  alert_threshold        = "0"
  alert_severity         = 5
  alert_digest_mode      = true
  alert_suppress         = true
  alert_suppress_period  = "1h"
  actions                = length(var.alert_emails) == 0 ? "" : "email"
  action_email_to        = length(var.alert_emails) == 0 ? null : join(",", var.alert_emails)
  action_email_use_tls   = true
}
