# Monitoring of PROD: alarm groups, outside checks, raw archive of the logs, metrics store and
# the way of the cluster alerts. infra/catalog/signal-owners.json says who collects what.
#
# Order of use (separate authorized actions, none of them is taken here):
#   1. operations topic and bus (ops-automation root), storage root with the bucket canary
#   2. one part after the other with enabled = false and its readback
#   3. enabled = true per part, after a synthetic alarm, alert or run of that part

variable "monitoring_design" {
  description = "Reviewed inputs of the monitoring parts. An absent part creates nothing."
  type = object({
    keys                 = object({ data = string, logs = string, operations = string })
    service_boundary_arn = string
    pod_boundary_arn     = string
    alarms               = optional(object({ resources = map(string), suppressor_alarm_name = optional(string), enabled = optional(bool, false) }))
    canaries = optional(object({
      runtime = object({ version = string, review_before = string })
      script  = object({ bucket_name = string, key = string, version_id = string })
      checks  = map(object({ endpoint = string, minutes = optional(number, 5) }))
      enabled = optional(bool, false)
    }))
    log_archive     = optional(object({ log_groups = map(string), enabled = optional(bool, false) }))
    metrics         = optional(object({ retention_days = optional(number, 150) }))
    trace_collector = optional(object({ cluster_name = string, namespace = string, service_account = string }))
    cluster_alerts  = optional(object({ cluster_name = string, namespace = string, service_account = string, enabled = optional(bool, false) }))
  })
  default = null

  validation {
    condition     = var.monitoring_design == null
    error_message = "M2a draft only. monitoring_design must remain null pending authorization."
  }
  validation {
    condition = var.monitoring_design == null ? true : !anytrue([
      try(var.monitoring_design.alarms.enabled, false), try(var.monitoring_design.canaries.enabled, false), try(var.monitoring_design.log_archive.enabled, false), try(var.monitoring_design.cluster_alerts.enabled, false)
    ])
    error_message = "Every part starts switched off. Switching one on is a separate authorized change."
  }
  validation {
    condition     = var.monitoring_design == null || try(var.monitoring_design.trace_collector, null) == null ? true : try(local.selection_functions.adot == true && local.selection_v1.or["apm"] != "datadog", false)
    error_message = "The X-Ray role belongs to the AWS native profile. With Datadog the collector sends its traces there."
  }
  validation {
    condition     = try(var.monitoring_design.metrics, null) == null ? true : try(local.selection_bound && local.selection_functions.metrics_amp, false)
    error_message = "The metrics workspace belongs to the Amazon Managed Service for Prometheus selection of this environment."
  }
}

locals {
  monitoring_topic = "arn:aws:sns:${module.context.scope.region}:${module.context.scope.account_id}:${module.context.scope.project}-${module.context.scope.environment}-sns-operations"
  monitoring_name  = "${module.context.scope.project}-${module.context.scope.environment}"
}

module "operations_alarms" {
  source   = "../../../../modules/operations_alarms"
  for_each = try(var.monitoring_design.alarms, null) == null ? {} : { this = var.monitoring_design.alarms }

  scope                 = module.context.scope
  enabled               = each.value.enabled
  resources             = each.value.resources
  suppressor_alarm_name = each.value.suppressor_alarm_name
  logs_key_arn          = var.monitoring_design.keys.logs
  topic_arn             = local.monitoring_topic
}

module "service_canaries" {
  source   = "../../../../modules/service_canaries"
  for_each = try(var.monitoring_design.canaries, null) == null ? {} : { this = var.monitoring_design.canaries }

  scope                    = module.context.scope
  enabled                  = each.value.enabled
  runtime                  = each.value.runtime
  script                   = each.value.script
  canaries                 = each.value.checks
  results                  = { bucket_name = "${local.monitoring_name}-s3-canary", key_arn = var.monitoring_design.keys.logs }
  permissions_boundary_arn = var.monitoring_design.service_boundary_arn
  topic_arn                = local.monitoring_topic
}

module "log_archive_delivery" {
  source   = "../../../../modules/log_archive_delivery"
  for_each = try(var.monitoring_design.log_archive, null) == null ? {} : { this = var.monitoring_design.log_archive }

  scope                    = module.context.scope
  enabled                  = each.value.enabled
  log_groups               = each.value.log_groups
  archive                  = { bucket_name = "${local.monitoring_name}-s3-data-raw", key_arn = var.monitoring_design.keys.data }
  logs_key_arn             = var.monitoring_design.keys.logs
  permissions_boundary_arn = var.monitoring_design.service_boundary_arn
  topic_arn                = local.monitoring_topic
}

module "metrics_workspace" {
  source   = "../../../../modules/metrics_workspace"
  for_each = try(var.monitoring_design.metrics, null) == null && try(var.monitoring_design.trace_collector, null) == null ? {} : { this = var.monitoring_design }

  scope           = module.context.scope
  workspace       = each.value.metrics == null ? null : { data_key_arn = each.value.keys.data, logs_key_arn = each.value.keys.logs, retention_days = each.value.metrics.retention_days }
  trace_collector = each.value.trace_collector == null ? null : merge(each.value.trace_collector, { permissions_boundary_arn = each.value.pod_boundary_arn })
}

module "cluster_alert_route" {
  source   = "../../../../modules/cluster_alert_route"
  for_each = try(var.monitoring_design.cluster_alerts, null) == null ? {} : { this = var.monitoring_design.cluster_alerts }

  scope                = module.context.scope
  enabled              = each.value.enabled
  operations_key_arn   = var.monitoring_design.keys.operations
  sender               = { cluster_name = each.value.cluster_name, namespace = each.value.namespace, service_account = each.value.service_account, permissions_boundary_arn = var.monitoring_design.pod_boundary_arn }
  service_boundary_arn = var.monitoring_design.service_boundary_arn
  event_bus_name       = "${local.monitoring_name}-eventbus-ops"
  topic_arn            = local.monitoring_topic
}

output "monitoring_candidate" {
  description = "Configured parts. No alarm, check, alert or archive object was seen."
  value = var.monitoring_design == null ? null : {
    status               = "BLOCKED"
    activation_permitted = false
    alarms               = try(module.operations_alarms["this"].alarms, null)
    canaries             = try(module.service_canaries["this"].canaries, null)
    log_archive          = try(module.log_archive_delivery["this"].archive, null)
    metrics              = one([for m in module.metrics_workspace : m.metrics])
    trace_collector_role = try(module.metrics_workspace["this"].metrics.trace_collector_role, null)
    cluster_alerts       = try(module.cluster_alert_route["this"].route, null)
    blockers             = ["SYNTHETIC_ALARM_PENDING", "CANARY_RUNTIME_READBACK_PENDING", "ARCHIVE_READBACK_PENDING", "ALERT_ROUTE_READBACK_PENDING"]
  }
}
