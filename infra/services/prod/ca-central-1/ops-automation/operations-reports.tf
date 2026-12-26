# Scheduled log queries, reports and the impact of image vulnerabilities.
#
# Order of use (separate authorized actions, none of them is taken here):
#   1. approved-operations.tf (bus intake, topic, failure queue) and its readback
#   2. artifact with the release index, then this file with enabled = false
#   3. one query and one report by hand with a synthetic window; enabled = true afterwards

variable "operations_reports_design" {
  description = "Reviewed inputs of the reports."
  type = object({
    artifact             = object({ s3_bucket = string, s3_key = string, s3_object_version = string })
    release_index_sha256 = string
    keys                 = object({ operations = string, logs = string, response = string })
    log_group_arns       = object({ api_access = string, kubernetes_events = string })
    enabled              = optional(bool, false)
  })
  default = null

  validation {
    condition     = var.operations_reports_design == null
    error_message = "M2a draft only. operations_reports_design must remain null pending authorization."
  }
  validation {
    condition     = var.operations_reports_design == null ? true : !var.operations_reports_design.enabled
    error_message = "The reports start switched off. Switching them on is a separate authorized change."
  }
}

module "operations_reports" {
  source   = "../../../../modules/operations_reports"
  for_each = var.operations_reports_design == null ? {} : { this = var.operations_reports_design }

  scope                = module.context.scope
  enabled              = each.value.enabled
  artifact             = each.value.artifact
  release_index_sha256 = each.value.release_index_sha256
  keys                 = each.value.keys
  log_group_arns       = each.value.log_group_arns
  event_bus_name       = "${module.context.scope.project}-${module.context.scope.environment}-eventbus-ops"
  topic_arn            = "arn:aws:sns:${module.context.scope.region}:${module.context.scope.account_id}:${module.context.scope.project}-${module.context.scope.environment}-sns-operations"
  failure_queue_arn    = "arn:aws:sqs:${module.context.scope.region}:${module.context.scope.account_id}:${module.context.scope.project}-${module.context.scope.environment}-sqs-ops-failed-starts"
}

output "operations_reports_candidate" {
  description = "Configured reports. No query ran and no report was sent."
  value = var.operations_reports_design == null ? null : {
    status               = "BLOCKED"
    activation_permitted = false
    schedules            = module.operations_reports["this"].reports.schedules
    role_arns            = module.operations_reports["this"].reports.role_arns
    blockers             = ["RELEASE_INDEX_PENDING", "FIRST_REPORT_READBACK_PENDING"]
  }
}
