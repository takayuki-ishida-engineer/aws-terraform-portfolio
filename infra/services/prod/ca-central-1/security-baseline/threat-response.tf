# Response to security signals and the event rules that feed it.
#
# Order of use (separate authorized actions, none of them is taken here):
#   1. boundaries on the workload roles (access root) and the tag response = isolate on the
#      instances and scaling groups that may be isolated
#   2. evidence bucket with the role of the contain function as its only writer
#   3. this file with enabled = false; readback of the three role policies
#   4. recipients confirmed for both topics, then enabled = true: signals, decisions and
#      notices run, and every containment waits for a person
#   5. control record "enforce" by a responder, only after the operator of the account has
#      accepted the behavior under an approval of their own. This portfolio ends before step 1.
# Rollback: control record "stopped", then enabled = false. Contained targets stay as they
# are until a person releases them.

variable "threat_response_design" {
  description = "Reviewed inputs of the response. Names of people and addresses stay in the untracked local.auto.tfvars."
  type = object({
    artifact          = object({ s3_bucket = string, s3_key = string, s3_object_version = string })
    keys              = object({ operations = string, evidence = string, logs = string })
    approver_role_ids = set(string)
    limits_version    = string
    targets = object({
      vpc_id                 = string
      boundary_arns          = set(string)
      firewall_arn           = optional(string)
      protected_role_names   = set(string)
      protected_user_names   = optional(set(string), [])
      known_user_names       = optional(set(string), [])
      protected_instance_ids = optional(set(string), [])
      scheduled_instance_ids = optional(set(string), [])
    })
    recipients              = optional(map(object({ topic = string, protocol = string, endpoint = string })), {})
    secret_reader_role_arns = set(string)
    service_boundary_arn    = string
    enabled                 = optional(bool, false)
  })
  default = null

  validation {
    condition     = var.threat_response_design == null
    error_message = "M2a draft only. threat_response_design must remain null pending authorization."
  }
  validation {
    condition     = var.threat_response_design == null ? true : !var.threat_response_design.enabled
    error_message = "The response starts switched off. Switching it on is a separate authorized change after the readback."
  }
}

locals {
  response = var.threat_response_design == null ? {} : { this = var.threat_response_design }
}

module "threat_response" {
  source   = "../../../../modules/threat_response"
  for_each = local.response

  scope                = module.context.scope
  enabled              = each.value.enabled
  artifact             = each.value.artifact
  keys                 = each.value.keys
  evidence_bucket_name = "${module.context.scope.project}-${module.context.scope.environment}-s3-evidence"
  targets              = each.value.targets
  approver_role_ids    = each.value.approver_role_ids
  limits               = { version = each.value.limits_version }
  recipients           = each.value.recipients
  forwarded_rules      = module.security_event_rules[each.key].forwarded_from_us_east_1
}

module "security_event_rules" {
  source   = "../../../../modules/security_event_rules"
  for_each = local.response

  scope                    = module.context.scope
  enabled                  = each.value.enabled
  intake_queue_arn         = module.threat_response[each.key].destinations.intake_queue_arn
  dead_letter_queue_arn    = module.threat_response[each.key].destinations.dead_letter_queue_arn
  notification_topic_arn   = module.threat_response[each.key].destinations.notification_topic_arn
  secret_reader_role_arns  = each.value.secret_reader_role_arns
  permissions_boundary_arn = each.value.service_boundary_arn
}

output "threat_response_candidate" {
  description = "Configured response. No event was received and no target was contained."
  value = var.threat_response_design == null ? null : {
    status               = "BLOCKED"
    activation_permitted = false
    response             = module.threat_response["this"].configured
    responder_access     = module.threat_response["this"].responder_access
    rule_states          = module.security_event_rules["this"].rule_states
    forwarded            = module.security_event_rules["this"].forwarded_from_us_east_1
    blockers             = ["ROLE_POLICY_READBACK_PENDING", "RECIPIENT_CONFIRMATION_PENDING", "OPERATOR_ACCEPTANCE_PENDING", "CONTROL_RECORD_ABSENT"]
  }
}
