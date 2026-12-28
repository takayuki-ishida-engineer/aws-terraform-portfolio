# A4 data search is independent of the AI backend selection.
variable "data_search_domain" {
  type = object({
    engine_version          = string
    instance_type           = string
    instance_count          = number
    volume_size             = number
    subnet_keys             = set(string)
    master_role_key         = string
    application_role_key    = string
    emr_writer_role_key     = optional(string)
    application_index_names = set(string)
    emr_index_names         = optional(set(string), [])
  })
  default = null

  validation {
    condition     = var.data_search_domain == null
    error_message = "M2a draft only. data_search_domain must remain null pending authorization."
  }

  validation {
    condition = try(alltrue([
      for search_subnets in [try([for k in var.data_search_domain.subnet_keys : local.wh_private[k]], [])] : alltrue([
        for search_minimum in [try(3 * ceil(var.data_search_domain.instance_count / length(search_subnets)), null)] : (
          var.data_search_domain == null ? true : try(
            try(var.configuration.opensearch, null) == null &&
            can(regex("^[a-z][a-z0-9-]{2,27}$", local.search_name)) &&
            can(regex("^OpenSearch_[0-9]+[.][0-9]+$", var.data_search_domain.engine_version)) &&
            can(regex("^[a-z0-9][a-z0-9.-]*[.]search$", var.data_search_domain.instance_type)) &&
            var.data_search_domain.volume_size >= 1 && var.data_search_domain.volume_size <= 16384 && floor(var.data_search_domain.volume_size) == var.data_search_domain.volume_size &&
            var.data_search_domain.instance_count >= 1 && var.data_search_domain.instance_count <= 80 && floor(var.data_search_domain.instance_count) == var.data_search_domain.instance_count &&
            length(var.data_search_domain.subnet_keys) >= 1 && length(var.data_search_domain.subnet_keys) <= 3 && var.data_search_domain.instance_count % length(var.data_search_domain.subnet_keys) == 0 &&
            length(var.data_search_domain.application_index_names) >= 1 && length(var.data_search_domain.application_index_names) <= 64 &&
            alltrue([for idx in var.data_search_domain.application_index_names : can(regex("^[a-z0-9][a-z0-9_-]{0,62}$", idx))]) &&
            length(setsubtract(var.data_search_domain.emr_index_names, var.data_search_domain.application_index_names)) == 0 &&
            (var.data_search_domain.emr_writer_role_key == null ? length(var.data_search_domain.emr_index_names) == 0 : length(var.data_search_domain.emr_index_names) > 0) &&
            var.warehouse_network_reference.scope == var.scope && var.warehouse_compute_reference.scope == var.scope &&
            var.warehouse_compute_reference.vpc_id == local.wh_vpc && local.search_nodes["eks-node"] != null &&
            local.wh_data_key != null &&
            length(search_subnets) == length(var.data_search_domain.subnet_keys) &&
            length(distinct([for r in search_subnets : r.subnet_id])) == length(search_subnets) &&
            length(distinct([for r in search_subnets : r.availability_zone_id])) == length(search_subnets) &&
            alltrue([for r in search_subnets :
              r.tier == "private" && r.vpc_id == local.wh_vpc && r.planning_status == "within_static_ceiling" &&
              r.planned_remaining_ipv4 >= search_minimum && r.required_free_ipv4 >= search_minimum
          ]), false)
        )
      ])
    ]), false)
    error_message = "Require exclusive A4 configuration, scoped private placement, planned IPv4 reserve, data key and literal index selections."
  }

  validation {
    condition = try(alltrue([
      for search_app in [try(local.wh_roles[var.data_search_domain.application_role_key], null)] : alltrue([
        for search_master in [try(local.wh_roles[var.data_search_domain.master_role_key], null)] : alltrue([
          for search_writer in [try(local.wh_roles[var.data_search_domain.emr_writer_role_key], null)] : alltrue([
            for search_a4_roles in [compact([search_master, search_app, search_writer])] : alltrue([
              for search_emr in [try(var.data_search_domain.emr_writer_role_key, null) != null] : (
                var.data_search_domain == null ? true : try(
                  length(search_a4_roles) == (search_emr ? 3 : 2) &&
                  length(distinct(search_a4_roles)) == length(search_a4_roles) &&
                  (search_emr ? (
                    local.wh_emr != null && var.data_search_domain.emr_writer_role_key == local.wh_emr.execution_role_key &&
                    search_writer == local.wh_roles[local.wh_emr.execution_role_key] &&
                    search_writer == local.spark_manifest.execution_role_arn
                ) : true), false)
              )
            ])
          ])
        ])
      ])
    ]), false)
    error_message = "Require distinct master and application roles and bind any writer to the selected Spark execution identity."
  }
}

locals {
  search_prefix   = "${var.scope.project}-${var.scope.environment}"
  search_name     = "${local.search_prefix}-data-search"
  search_nodes    = try(tomap({ "eks-node" = var.warehouse_compute_reference.node_security_group_id }), null)
  search_subnets  = try([for k in var.data_search_domain.subnet_keys : local.wh_private[k]], [])
  search_minimum  = try(3 * ceil(var.data_search_domain.instance_count / length(local.search_subnets)), null)
  search_emr      = try(var.data_search_domain.emr_writer_role_key, null) != null
  search_master   = try(local.wh_roles[var.data_search_domain.master_role_key], null)
  search_app      = try(local.wh_roles[var.data_search_domain.application_role_key], null)
  search_writer   = try(local.wh_roles[var.data_search_domain.emr_writer_role_key], null)
  search_a4_roles = compact([local.search_master, local.search_app, local.search_writer])
  search_emr_sg   = local.search_emr ? try(aws_security_group.warehouse_processing["emr"].id, null) : null
  search_sources = var.data_search_domain == null ? tomap({}) : tomap(merge(
    { "eks-node" = try(local.search_nodes["eks-node"], null) },
    local.search_emr ? { emr = local.search_emr_sg } : {}
  ))

  search_prepared = var.data_search_domain == null ? null : {
    name                    = local.search_name
    engine_version          = var.data_search_domain.engine_version
    instance_type           = var.data_search_domain.instance_type
    instance_count          = var.data_search_domain.instance_count
    volume_size             = var.data_search_domain.volume_size
    subnet_ids              = sort([for r in local.search_subnets : r.subnet_id])
    security_group_ids      = [aws_security_group.data_search["candidate"].id]
    key_arn                 = local.wh_data_key
    master_role_arn         = local.search_master
    application_role_arn    = local.search_app
    emr_writer_role_arn     = local.search_writer
    application_index_names = var.data_search_domain.application_index_names
    emr_index_names         = var.data_search_domain.emr_index_names
    log_key_arn             = local.wh_log_key
  }
}

resource "aws_security_group" "data_search" {
  for_each = var.data_search_domain == null ? {} : { candidate = var.data_search_domain }
  name     = "${local.search_prefix}-sg-data-search"
  vpc_id   = local.wh_vpc
  tags     = { Name = "${local.search_prefix}-sg-data-search", service = "sg" }
}

resource "aws_vpc_security_group_ingress_rule" "data_search_https" {
  for_each                     = local.search_sources
  security_group_id            = aws_security_group.data_search["candidate"].id
  referenced_security_group_id = each.value
  ip_protocol                  = "tcp"
  from_port                    = 443
  to_port                      = 443
  tags                         = { Name = "${local.search_prefix}-sg-data-search-in-${each.key}", service = "sg" }

  lifecycle {
    precondition {
      condition = try(
        each.value != null && each.value != aws_security_group.data_search["candidate"].id &&
      length(distinct(values(local.search_sources))) == length(local.search_sources), false)
      error_message = "A4 requires distinct workload and domain security groups."
    }
  }
}

resource "aws_vpc_security_group_egress_rule" "emr_data_search" {
  for_each                     = local.search_emr ? { candidate = true } : {}
  security_group_id            = local.search_emr_sg
  referenced_security_group_id = aws_security_group.data_search["candidate"].id
  ip_protocol                  = "tcp"
  from_port                    = 443
  to_port                      = 443
  tags                         = { Name = "${local.search_prefix}-sg-emr-out-data-search", service = "sg" }

  lifecycle {
    precondition {
      condition     = local.search_emr_sg != null && local.search_emr_sg != aws_security_group.data_search["candidate"].id
      error_message = "Require a dedicated EMR client SG distinct from the A4 domain SG."
    }
  }
}

output "data_search_reference_candidate" {
  value = var.data_search_domain == null ? null : {
    schema_version       = 1
    status               = "BLOCKED"
    scope                = var.scope
    purpose              = "a4-data"
    resources            = module.composition.data_search_resources_candidate
    activation_permitted = false
  }
}

output "search_boundary_reference_candidate" {
  value = {
    schema_version       = 1
    status               = "BLOCKED"
    scope                = var.scope
    vpc_id               = try(local.wh_vpc, null)
    activation_permitted = false
    boundaries = merge(
      var.data_search_domain == null ? {} : {
        "a4-data" = {
          security_group_id                  = aws_security_group.data_search["candidate"].id
          approved_source_security_group_ids = local.search_sources
          port                               = 443
          protocol                           = "tcp"
          tls_required                       = true
        }
      },
      var.ai_search_collection == null ? {} : {
        "ai-vector" = {
          security_group_id                  = module.ai_search_collection["candidate"].endpoint_security_group_id
          approved_source_security_group_ids = module.ai_search_collection["candidate"].data_access_boundary_candidate.approved_source_security_group_ids
          port                               = 443
          protocol                           = "tcp"
          tls_required                       = true
        }
      }
    )
  }
}
