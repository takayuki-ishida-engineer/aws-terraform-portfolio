# Explicit generic, BMC Helix v2 and PagerDuty v2 delivery modes are available
# in source. Purpose keys such as helix and pagerduty do not select a mode.
# Technology Selection is not wired. Activation remains prohibited.
#
# M2a: event_integration_adapter must stay null, so nothing is created and activation
# is unchanged.

variable "event_integration_adapter" {
  description = "Event integration adapter candidates keyed by purpose (for example helix)."
  type = map(object({
    source_topic_arns = set(string)
    helix_route       = optional(object({ dispatch_rule_arn = string, alarm_arns = list(string), baseline_receipt_sha256 = string }))
    destination = object({
      delivery_mode      = optional(string, "generic")
      endpoint_url       = string
      allowed_hosts      = set(string)
      auth_header_name   = optional(string, "Authorization")
      secret_arn         = optional(string)
      secret_kms_key_arn = optional(string)
      helix_readback = optional(object({
        secret_arn   = string, secret_kms_key_arn = optional(string), tenant_id = string, user_id = string,
        principal_id = string, api_version = string, owner_receipt_sha256 = string, visibility_receipt_sha256 = string
      }))
      mapping_json = optional(string, "{}")
    })
    network = object({
      vpc_id     = string
      subnet_ids = list(string)
    })
    lambda_artifact = object({
      s3_bucket         = string
      s3_key            = string
      s3_object_version = string
    })
    alarm_topic_arn       = string
    queue_kms_key_arn     = optional(string)
    table_kms_key_arn     = optional(string)
    log_kms_key_arn       = optional(string)
    log_retention_in_days = optional(number)
  }))
  default = null
  validation {
    condition     = var.event_integration_adapter == null
    error_message = "M2a draft only. event_integration_adapter must remain null pending authorization."
  }
}

module "event_integration_adapter" {
  source                   = "../../../../modules/event_integration_adapter"
  for_each                 = var.event_integration_adapter == null ? {} : var.event_integration_adapter
  permissions_boundary_arn = try(var.role_boundaries.service, null)

  expected_scope    = { environment = var.scope.environment, partition = var.scope.partition, region = var.scope.region, account_id = var.scope.account_id }
  name_prefix       = local.preimpl_name_prefix
  purpose           = each.key
  source_topic_arns = each.value.source_topic_arns
  destination       = each.value.destination
  helix_route       = each.value.helix_route
  network           = each.value.network
  lambda_artifact   = each.value.lambda_artifact
  alarm_topic_arn   = each.value.alarm_topic_arn
  queue_kms_key_arn = each.value.queue_kms_key_arn
  table_kms_key_arn = each.value.table_kms_key_arn
  log_kms_key_arn   = each.value.log_kms_key_arn
  # 30 / 90 / 365 days DEV / STG / PROD unless the entry overrides it.
  log_retention_in_days = coalesce(each.value.log_retention_in_days, var.scope.environment == "prod" ? 365 : (var.scope.environment == "stg" ? 90 : 30))
}

output "event_integration_adapter" {
  description = "Per purpose: queues, function, dedupe table, egress requirements and alarm names. Empty while the input is null."
  value = { for k, m in module.event_integration_adapter : k => {
    queue_arns          = m.queue_arns
    function_arn        = m.function_arn
    dedupe_table_name   = m.dedupe_table_name
    egress_requirements = m.egress_requirements
    alarm_names         = m.alarm_names
  } }
}

output "helix_queue_reference_candidate" {
  value = merge(local.signal_envelope, { queue_ref = try(local.selection_bound && local.selection_functions.bmc_helix &&
    module.event_integration_adapter["helix"].queue_key_arn != null, false) ? {
    events_queue_arn   = module.event_integration_adapter["helix"].queue_arns.events
    processing_dlq_arn = module.event_integration_adapter["helix"].queue_arns.dlq
    queue_kms_key_arn  = module.event_integration_adapter["helix"].queue_key_arn
    function_arn       = module.event_integration_adapter["helix"].function_arn
    dedupe_table_arn   = module.event_integration_adapter["helix"].dedupe_table_arn
  } : null })
}
