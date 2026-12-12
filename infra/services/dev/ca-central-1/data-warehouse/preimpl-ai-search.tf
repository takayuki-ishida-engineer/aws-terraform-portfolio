# Pre-implementation (local branch asset): Technology Selection
# ai_search = amazon_opensearch_service (AI Search & Data Platform, RAG vector / hybrid
# search only). A private VECTORSEARCH collection, separate from the A4 data search
# managed domain (configuration.opensearch) and from the log analytics collection in
# the observability root. Index mappings and the embedding pipeline belong to the
# application and are not created here.
#
# M2a: ai_search_collection must stay null, so nothing is created and activation is
# unchanged.

variable "ai_search_collection" {
  description = "AI search OpenSearch Serverless collection candidate (opensearch_serverless_collection, purpose vector)."
  type = object({
    kms_key_arn = string
    network = object({
      vpc_id                             = string
      subnet_ids                         = set(string)
      approved_source_security_group_ids = map(string)
    })
    standby_replicas      = optional(bool, true)
    writer_principal_arns = set(string)
    reader_principal_arns = optional(set(string), [])
  })
  default = null
  validation {
    condition     = var.ai_search_collection == null
    error_message = "M2a draft only. ai_search_collection must remain null pending authorization."
  }
}

module "ai_search_collection" {
  source   = "../../../../modules/opensearch_serverless_collection"
  for_each = var.ai_search_collection == null ? {} : { candidate = var.ai_search_collection }

  expected_scope        = { environment = var.scope.environment, partition = var.scope.partition, region = var.scope.region, account_id = var.scope.account_id }
  name_prefix           = "${var.scope.project}-${var.scope.environment}"
  purpose               = "vector"
  kms_key_arn           = each.value.kms_key_arn
  network               = each.value.network
  standby_replicas      = each.value.standby_replicas
  writer_principal_arns = each.value.writer_principal_arns
  reader_principal_arns = each.value.reader_principal_arns
}

output "ai_search_collection_candidate" {
  value = { for k, m in module.ai_search_collection : k => { collection_arn = m.collection_arn, collection_endpoint = m.collection_endpoint, required_identity_statement = m.required_identity_statement } }
}
