# Detection sources beyond the nine account services of audit-threat-boundary.tf:
# the searchable copy of the audit trail, the data event trail, the GuardDuty protection
# plans, the Security Lake and the signals from logs.
#
# Order of use (separate authorized actions, none of them is taken here):
#   1. kms and storage: keys, audit bucket with both trail sources, destination buckets
#   2. this root: log group and role, trails with logging off, detector, plans, lake
#   3. readback of policies, retention and one synthetic delivery per destination
#   4. logging on, then the event rules (threat-response.tf)

variable "detection_design" {
  description = "Reviewed inputs of the detection sources. detector_id names an existing detector; null uses the detector that this root creates."
  type = object({
    detector_id           = optional(string)
    logs_key_arn          = string
    sensitive_bucket_arns = set(string)
    operation_table_arns  = optional(set(string), [])
    boundary_arn          = string
    ai_services_in_use    = optional(bool, false)
    web_acls              = optional(map(object({ name = string })), {})
    data_logging_enabled  = optional(bool, false)
    lake = optional(object({
      kms_key_arn            = string
      lifecycle_state        = optional(string, "active")
      retention_days         = optional(number, 400)
      sources                = optional(set(string), ["EKS_AUDIT", "ROUTE53", "SH_FINDINGS", "VPC_FLOW", "WAF"])
      organization_trail_arn = optional(string)
      collected_account_ids  = optional(set(string))
      subscriber = optional(object({
        vendor                = string
        subscriber_account_id = string
        external_id           = string
        source_names          = set(string)
      }))
    }))
  })
  default = null

  validation {
    condition     = var.detection_design == null
    error_message = "M2a draft only. detection_design must remain null pending authorization."
  }
  validation {
    condition     = var.detection_design == null ? true : !var.detection_design.data_logging_enabled
    error_message = "The data event trail starts without logging. Switching it on is a separate authorized change after the readback."
  }
  validation {
    condition = try(var.detection_design.lake.subscriber, null) == null ? true : try(
      local.selection_bound &&
      lookup({ splunk_enterprise_security = local.selection_functions.siem_splunk, elastic_security = local.selection_functions.siem_elastic }, var.detection_design.lake.subscriber.vendor, false) &&
      length(setsubtract(var.detection_design.lake.subscriber.source_names, var.detection_design.lake.sources)) == 0, false
    )
    error_message = "The lake has one reader: the selected SIEM, with sources that the lake collects."
  }
}

locals {
  detection = var.detection_design == null ? {} : { this = var.detection_design }
  lake      = var.detection_design == null ? {} : { for name, lake in { this = var.detection_design.lake } : name => lake if lake != null }
}

module "audit_log_delivery" {
  source   = "../../../../modules/audit_log_delivery"
  for_each = local.detection

  scope                    = module.context.scope
  kms_key_arn              = each.value.logs_key_arn
  permissions_boundary_arn = each.value.boundary_arn
}

module "cloudtrail_data_events" {
  source   = "../../../../modules/cloudtrail_data_events"
  for_each = local.detection

  scope                 = module.context.scope
  audit_bucket_name     = "${module.context.scope.project}-${module.context.scope.environment}-s3-audit"
  kms_key_arn           = each.value.logs_key_arn
  sensitive_bucket_arns = each.value.sensitive_bucket_arns
  operation_table_arns  = each.value.operation_table_arns
  logging_enabled       = each.value.data_logging_enabled
}

module "guardduty_protection_plans" {
  source   = "../../../../modules/guardduty_protection_plans"
  for_each = local.detection

  scope              = module.context.scope
  detector_id        = each.value.detector_id != null ? each.value.detector_id : try(module.composition.audit_threat_resources_candidate.threat_detection.guardduty_detector_id, null)
  ai_services_in_use = each.value.ai_services_in_use
}

module "security_lake_collection" {
  source   = "../../../../modules/security_lake_collection"
  for_each = local.lake

  scope                    = module.context.scope
  kms_key_arn              = each.value.kms_key_arn
  permissions_boundary_arn = var.detection_design.boundary_arn
  lifecycle_state          = each.value.lifecycle_state
  retention_days           = each.value.retention_days
  sources                  = each.value.sources
  organization_trail_arn   = each.value.organization_trail_arn
  collected_account_ids    = each.value.collected_account_ids != null ? each.value.collected_account_ids : toset([module.context.scope.account_id])
}

module "security_lake_subscriber" {
  source        = "../../../../modules/security_lake_subscriber"
  scope         = module.context.scope
  configuration = try(var.detection_design.lake.subscriber, null) == null ? null : merge(var.detection_design.lake.subscriber, { data_lake_arn = module.security_lake_collection["this"].lake.arn })
}

module "security_log_signals" {
  source   = "../../../../modules/security_log_signals"
  for_each = local.detection

  scope                         = module.context.scope
  trail_log_group_name          = module.audit_log_delivery[each.key].log_group_name
  query_log_group_name          = "/${module.context.scope.project}/${module.context.scope.environment}/r53/queries"
  firewall_alert_log_group_name = "/${module.context.scope.project}/${module.context.scope.environment}/nfw/alert"
  web_acls                      = each.value.web_acls
}

output "detection_candidate" {
  description = "Configured detection sources. Deliveries, agent coverage and findings need a readback."
  value = var.detection_design == null ? null : {
    status               = "BLOCKED"
    activation_permitted = false
    data_trail_arn       = module.cloudtrail_data_events["this"].expected_trail_arn
    data_trail_logging   = module.cloudtrail_data_events["this"].logging_enabled
    guardduty_features   = module.guardduty_protection_plans["this"].features
    guardduty_regions    = module.guardduty_protection_plans["this"].covered_regions
    lake                 = one([for m in module.security_lake_collection : m.lake])
    lake_reader          = module.security_lake_subscriber.subscriber_candidate
    alarm_names          = module.security_log_signals["this"].alarm_names
    query_names          = module.security_log_signals["this"].query_names
    # Without the organization trail the lake has no management events of this account.
    coverage_limits = concat(
      length(module.security_lake_collection) == 0 ? ["NO_SECURITY_LAKE"] : [],
      [for m in module.security_lake_collection : "LAKE_WITHOUT_MANAGEMENT_EVENTS" if m.lake.organization_trail == null],
    )
    blockers = ["LOG_DELIVERY_READBACK_PENDING", "GUARDDUTY_AGENT_COVERAGE_PENDING"]
  }
}
