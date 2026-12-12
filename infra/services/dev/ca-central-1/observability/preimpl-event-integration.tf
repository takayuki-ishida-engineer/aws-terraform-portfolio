# Pre-implementation (local branch asset, pass 7): OPTIONAL Technology Selection
# bmc_helix, implemented as the vendor-neutral event integration adapter
# (infra/modules/event_integration_adapter). The BMC-specific endpoint, credential and
# payload mapping are inputs; see ops/lambdas/event_forwarder/README.md.
#
# M2a: event_integration_adapter must stay null, so nothing is created and activation
# is unchanged.

variable "event_integration_adapter" {
  description = "Event integration adapter candidates keyed by purpose (for example helix)."
  type = map(object({
    source_topic_arns = set(string)
    destination = object({
      endpoint_url       = string
      allowed_hosts      = set(string)
      auth_header_name   = optional(string, "Authorization")
      secret_arn         = optional(string)
      secret_kms_key_arn = optional(string)
      mapping_json       = optional(string, "{}")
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
  source   = "../../../../modules/event_integration_adapter"
  for_each = var.event_integration_adapter == null ? {} : var.event_integration_adapter

  expected_scope    = { environment = var.scope.environment, partition = var.scope.partition, region = var.scope.region, account_id = var.scope.account_id }
  name_prefix       = local.preimpl_name_prefix
  purpose           = each.key
  source_topic_arns = each.value.source_topic_arns
  destination       = each.value.destination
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
