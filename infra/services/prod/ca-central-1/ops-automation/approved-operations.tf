# Execution of approved operations, intake of operational signals, monthly report of unused
# permissions and export of the operation records.
#
# Order of use (separate authorized actions, none of them is taken here):
#   1. operations tables and bus of this root, response table of the security-baseline root,
#      evidence and export buckets of the storage root with the roles below as writers, and
#      the roles of direct_key_role_arns in direct_use_role_arns of the kms root
#   2. this file with enabled = false; readback of the role policies and of the definitions
#   3. first full export of the two tables; its end time becomes the first window record
#   4. recipients confirmed, then enabled = true: signals, reports and exports run
#   5. control record "operations = run" by a responder, then one runbook at a time in
#      infra/catalog/operations-policy.json, each after its synthetic exercise
# Rollback: control record "stopped", then enabled = false. Finished changes stay.

variable "approved_operations_design" {
  description = "Reviewed inputs of the approved operations. Addresses of people stay in the untracked local.auto.tfvars."
  type = object({
    artifact          = object({ s3_bucket = string, s3_key = string, s3_object_version = string })
    keys              = object({ operations = string, evidence = string, logs = string })
    approver_role_ids = set(string)
    analyzer_name     = string
    origin_target     = optional(string)
    decisions         = optional(map(string), {})
    recipients        = optional(map(object({ protocol = string, endpoint = string })), {})
    targets = optional(object({
      redrive_queues = optional(map(object({ source_arn = string, dead_letter_arn = string, key_arn = string })), {})
      functions      = optional(set(string), [])
      database       = optional(object({ identifier = string, subnet_group = string, security_group_id = string, engine = string, instance_class = string, key_arn = string }))
    }), {})
    existing_documents = optional(map(object({ name = string, version = string, target_parameter = string, role_arn = string, targets = set(string) })), {})
    other_targets      = optional(map(set(string)), {})
    enabled            = optional(bool, false)
  })
  default = null

  validation {
    condition     = var.approved_operations_design == null
    error_message = "M2a draft only. approved_operations_design must remain null pending authorization."
  }
  validation {
    condition     = var.approved_operations_design == null ? true : !var.approved_operations_design.enabled
    error_message = "The operations start switched off. Switching them on is a separate authorized change after the readback."
  }
  validation {
    condition     = var.approved_operations_design == null ? true : try(var.operations_design.policy_store, null) == null
    error_message = "One writer per policy store: this design owns the AppConfig application of the operations."
  }
}

module "approved_operations" {
  source   = "../../../../modules/approved_operations"
  for_each = var.approved_operations_design == null ? {} : { this = var.approved_operations_design }

  scope                = module.context.scope
  enabled              = each.value.enabled
  origin_target        = each.value.origin_target
  artifact             = each.value.artifact
  keys                 = each.value.keys
  evidence_bucket_name = "${module.context.scope.project}-${module.context.scope.environment}-s3-evidence"
  export_bucket_name   = "${module.context.scope.project}-${module.context.scope.environment}-s3-ops-exports"
  request_table_arn    = "arn:aws:dynamodb:${module.context.scope.region}:${module.context.scope.account_id}:table/${module.context.scope.project}-${module.context.scope.environment}-ddb-response"
  event_bus_name       = "${module.context.scope.project}-${module.context.scope.environment}-eventbus-ops"
  analyzer_arn         = "arn:aws:access-analyzer:${module.context.scope.region}:${module.context.scope.account_id}:analyzer/${each.value.analyzer_name}"
  approver_role_ids    = each.value.approver_role_ids
  decisions            = each.value.decisions
  recipients           = each.value.recipients
  targets              = each.value.targets
  existing_documents   = each.value.existing_documents
  other_targets        = each.value.other_targets

  depends_on = [module.composition]
}

output "approved_operations_candidate" {
  description = "Configured operations. No request was read and nothing was executed."
  value = var.approved_operations_design == null ? null : {
    status               = "BLOCKED"
    activation_permitted = false
    operations           = module.approved_operations["this"].configured
    workflow_arn         = module.approved_operations["this"].workflow_arn
    evidence_writers     = module.approved_operations["this"].evidence_writer_role_arns
    direct_key_roles     = module.approved_operations["this"].direct_key_role_arns
    blockers             = ["ROLE_POLICY_READBACK_PENDING", "FIRST_FULL_EXPORT_PENDING", "RECIPIENT_CONFIRMATION_PENDING", "RUNBOOK_EXERCISES_PENDING", "CONTROL_RECORD_ABSENT"]
  }
}
