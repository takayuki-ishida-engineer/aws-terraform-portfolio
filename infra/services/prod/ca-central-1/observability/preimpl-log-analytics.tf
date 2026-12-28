# Pre-implementation (local branch asset): Technology Selection
# log_analytics = amazon_opensearch. A private TIMESERIES collection owned by this
# root, written only by log_stream_forwarder entries whose destination is
# "opensearchserverless". A4 data search (data-warehouse) and AI search are separate.
#
# M2a: log_analytics_collection must stay null, so nothing is created and activation
# is unchanged.

variable "log_analytics_collection" {
  description = "Log analytics OpenSearch Serverless collection candidate (opensearch_serverless_collection, purpose logs)."
  type = object({
    kms_key_arn = string
    network = object({
      vpc_id                             = string
      subnet_ids                         = set(string)
      approved_source_security_group_ids = map(string)
    })
    dashboards_access     = optional(bool, false)
    standby_replicas      = optional(bool, true)
    retention_days        = optional(number, 30)
    reader_principal_arns = optional(set(string), [])
  })
  default = null
  validation {
    condition     = var.log_analytics_collection == null
    error_message = "M2a draft only. log_analytics_collection must remain null pending authorization."
  }
}

locals {
  # Writer roles are named by log_stream_forwarder (<prefix>-role-firehose-<purpose>).
  # The ARN is built here instead of read from the module, which would make the
  # collection and the delivery stream depend on each other.
  log_analytics_writer_arns = var.log_stream_forwarder == null ? [] : [
    for purpose, entry in var.log_stream_forwarder :
    "arn:aws:iam::${var.scope.account_id}:role/${local.preimpl_name_prefix}-role-firehose-${purpose}"
    if entry.destination == "opensearchserverless"
  ]
}

module "log_analytics_collection" {
  source   = "../../../../modules/opensearch_serverless_collection"
  for_each = var.log_analytics_collection == null ? {} : { candidate = var.log_analytics_collection }

  expected_scope        = { environment = var.scope.environment, partition = var.scope.partition, region = var.scope.region, account_id = var.scope.account_id }
  name_prefix           = local.preimpl_name_prefix
  purpose               = "logs"
  kms_key_arn           = each.value.kms_key_arn
  network               = each.value.network
  dashboards_access     = each.value.dashboards_access
  standby_replicas      = each.value.standby_replicas
  retention_days        = each.value.retention_days
  writer_principal_arns = local.log_analytics_writer_arns
  reader_principal_arns = each.value.reader_principal_arns
}
