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
    writer_role_keys      = optional(set(string), [])
    reader_role_keys      = optional(set(string), [])
    index_names           = optional(set(string), [])
    standby_replicas      = optional(bool, true)
    writer_principal_arns = set(string)
    reader_principal_arns = optional(set(string), [])
  })
  default = null
  validation {
    condition = try(alltrue([
      for search_vector_subnets in [try([for r in local.wh_private : r if contains(var.ai_search_collection.network.subnet_ids, r.subnet_id)], [])] : (
        var.ai_search_collection == null ? true : try(
          var.warehouse_network_reference.scope == var.scope && var.warehouse_compute_reference.scope == var.scope &&
          var.warehouse_compute_reference.vpc_id == local.wh_vpc && var.ai_search_collection.network.vpc_id == local.wh_vpc &&
          var.ai_search_collection.network.approved_source_security_group_ids == local.search_nodes &&
          local.wh_data_key != null && var.ai_search_collection.kms_key_arn == local.wh_data_key &&
          length(search_vector_subnets) >= 2 && length(search_vector_subnets) <= 6 &&
          length(search_vector_subnets) == length(var.ai_search_collection.network.subnet_ids) &&
          length(distinct([for r in search_vector_subnets : r.availability_zone_id])) == length(search_vector_subnets) &&
          alltrue([for r in search_vector_subnets :
            r.tier == "private" && r.vpc_id == local.wh_vpc && r.planning_status == "within_static_ceiling" && r.planned_remaining_ipv4 > 0
        ]), false)
      )
    ]), false)
    error_message = "Require the platform node SG, data CMK and two to six private subnets with distinct AZs and positive planned capacity."
  }

  validation {
    condition = try(alltrue([
      for search_vector_readers in [try([for k in var.ai_search_collection.reader_role_keys : local.wh_roles[k]], [])] : alltrue([
        for search_vector_writers in [try([for k in var.ai_search_collection.writer_role_keys : local.wh_roles[k]], [])] : alltrue([
          for search_vector_roles in [concat(search_vector_writers, search_vector_readers)] : (
            var.ai_search_collection == null ? true : try(
              var.scope.environment == "prod" &&
              var.ai_search_collection.index_names == toset(["ai-docs-v1"]) &&
              var.ai_search_collection.standby_replicas &&
              alltrue([for name in var.ai_search_collection.index_names : can(regex("^[a-z0-9][a-z0-9_-]{0,62}$", name))]) &&
              length(setintersection(var.ai_search_collection.index_names, try(var.data_search_domain.application_index_names, toset([])))) == 0 &&
              length(search_vector_writers) >= 1 && length(search_vector_writers) <= 10 &&
              length(search_vector_readers) >= 1 && length(search_vector_readers) <= 10 &&
              var.ai_search_collection.writer_principal_arns == toset(search_vector_writers) &&
              var.ai_search_collection.reader_principal_arns == toset(search_vector_readers) &&
              length(distinct(search_vector_roles)) == length(search_vector_roles) &&
            length(setintersection(toset(search_vector_roles), toset(local.search_a4_roles))) == 0, false)
          )
        ])
      ])
    ]), false)
    error_message = "Require literal vector indexes and distinct reviewed writer and reader roles separate from A4."
  }

  validation {
    condition     = var.ai_search_collection == null
    error_message = "M2a draft only. ai_search_collection must remain null pending authorization."
  }
  validation {
    condition     = var.ai_search_collection == null ? true : try(local.selection_bound && (local.selection_functions.ai_aoss), false)
    error_message = "Require compatible scoped settings for ai_search_collection."
  }
}

locals {
  search_vector_subnets = try([for r in local.wh_private : r if contains(var.ai_search_collection.network.subnet_ids, r.subnet_id)], [])
  search_vector_writers = try([for k in var.ai_search_collection.writer_role_keys : local.wh_roles[k]], [])
  search_vector_readers = try([for k in var.ai_search_collection.reader_role_keys : local.wh_roles[k]], [])
  search_vector_roles   = concat(local.search_vector_writers, local.search_vector_readers)
}

module "ai_search_collection" {
  source   = "../../../../modules/opensearch_serverless_collection"
  for_each = var.ai_search_collection == null ? {} : { candidate = var.ai_search_collection }

  expected_scope = { environment = var.scope.environment, partition = var.scope.partition, region = var.scope.region, account_id = var.scope.account_id }
  name_prefix    = "${var.scope.project}-${var.scope.environment}"
  purpose        = "vector"
  kms_key_arn    = local.wh_data_key
  network = {
    vpc_id                             = local.wh_vpc
    subnet_ids                         = toset([for r in local.search_vector_subnets : r.subnet_id])
    approved_source_security_group_ids = local.search_nodes
  }
  dashboards_access     = false
  vector_index_names    = each.value.index_names
  standby_replicas      = each.value.standby_replicas
  writer_principal_arns = toset(local.search_vector_writers)
  reader_principal_arns = toset(local.search_vector_readers)
}

output "ai_search_collection_candidate" {
  value = { for k, m in module.ai_search_collection : k => { collection_arn = m.collection_arn, collection_endpoint = m.collection_endpoint, required_identity_statement = m.required_identity_statement,
    collection_name = m.collection_name, vpc_endpoint_id = m.vpc_endpoint_id,
  endpoint_security_group_id = m.endpoint_security_group_id, data_access_boundary_candidate = m.data_access_boundary_candidate } }
}

output "ai_search_reference_candidate" {
  value = var.ai_search_collection == null ? null : {
    schema_version                 = 1
    status                         = "BLOCKED"
    scope                          = var.scope
    backend                        = "amazon_opensearch_service"
    purpose                        = "vector"
    data_access_boundary_candidate = module.ai_search_collection["candidate"].data_access_boundary_candidate
    activation_permitted           = false
  }
}
