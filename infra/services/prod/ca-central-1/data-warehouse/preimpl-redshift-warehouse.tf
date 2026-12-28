# Pre-implementation (pass 10): parameterized Redshift Serverless warehouse (R5
# "Redshift Serverless", Technology Selection data_warehouse = redshift_serverless).
#
# This is the activation path that replaces the fixture-gated Closed Draft
# configuration.redshift_serverless (stacks/data-warehouse -> modules/redshift_serverless,
# EVR fixed true, three subnets). The two must never be enabled together: the check
# below fails if both are set, even though M2a validation already keeps both null.
#
# M2a: redshift_warehouse must stay null, so nothing is created and activation is
# unchanged. Environment values (subnets, client SGs, keys, buckets, supported AZ IDs)
# come with the environment PR.
#
# Topology per environment (R5: EKS and the application stay on two AZs):
# - two_az: enhanced_vpc_routing = false, warehouse subnets wh1/wh2 (reference
#   10.40.30.0/24 cac1-az1-side and 10.40.31.0/24). Needs the formal exception
#   REDSHIFT-EVR-OFF-2AZ (module output security_exception); no approval is recorded here.
# - three_az: enhanced_vpc_routing = true, adds wh3 (reference 10.40.32.0/24) in a third
#   supported AZ ID. No exception needed. This is the candidate for stg/prod.
# Supported Redshift Serverless AZ IDs are not published per Region in the AWS guide
# (checked 2026-12-12); the operator reads them in the Redshift console and supplies
# them (supported_az_ids). They are not guessed here.

variable "redshift_warehouse" {
  description = "Redshift Serverless warehouse candidate (redshift_serverless_warehouse)."
  type = object({
    vpc_id = string
    # Equality assertions against network_subnet_capacity_candidate.
    subnets                           = map(object({ id = string, cidr_block = string, az_id = string }))
    supported_az_ids                  = set(string)
    allowed_source_security_group_ids = map(string)
    s3_prefix_list_id                 = optional(string)
    endpoint_security_group_id        = optional(string)
    namespace_kms_key_arn             = string
    admin_secret_kms_key_arn          = string
    read_prefixes                     = map(set(string))
    sink                              = optional(object({ purpose = string, prefix = string }))
    write_prefix                      = optional(string, "unload/")
    read_bucket_arns                  = set(string)
    write_bucket_arns                 = optional(set(string), [])
    bucket_kms_key_arns               = set(string)
    # Optional override of the matrix topology (for example a DEV three-AZ rehearsal).
    enhanced_vpc_routing = optional(bool)
  })
  default = null
  validation {
    condition = try(alltrue([
      for wh_endpoint_sg in [try(one(distinct([for e in local.wh_interfaces : one(e.security_group_ids)
        if e.private_dns_enabled && length(e.security_group_ids) == 1 && contains(e.security_group_ids, var.redshift_warehouse.endpoint_security_group_id)
        ])), null)] : alltrue([
        for wh_evr in [coalesce(try(var.redshift_warehouse.enhanced_vpc_routing, null), local.redshift_settings.evr)] : alltrue([
          for wh_min_free in [!wh_evr ? 3 : (
            local.wh_rpu <= 8 ? 9 : local.wh_rpu <= 32 ? 13 : local.wh_rpu <= 64 ? 21 :
            local.wh_rpu <= 128 ? 37 : local.wh_rpu <= 256 ? 69 : local.wh_rpu <= 512 ? 133 : 261
            )] : alltrue([
            for wh_records in [try({ for r in var.warehouse_network_reference.subnets : r.subnet_key => r
              if r.tier == "warehouse" && contains(keys(var.redshift_warehouse.subnets), r.subnet_key)
              }, {})] : alltrue([
              for wh_subnets in [tomap({ for k, r in wh_records : k => { id = r.subnet_id, cidr_block = r.cidr_block, az_id = r.availability_zone_id } })] : (
                var.redshift_warehouse == null ? true : try(
                  var.scope.environment == "prod" && wh_evr &&
                  try(var.configuration.redshift_serverless, null) == null &&
                  var.redshift_warehouse.vpc_id == local.wh_vpc &&
                  var.warehouse_compute_reference.vpc_id == local.wh_vpc &&
                  var.redshift_warehouse.allowed_source_security_group_ids == local.wh_sources &&
                  var.redshift_warehouse.subnets == wh_subnets &&
                  length(wh_records) >= (wh_evr ? 3 : 2) &&
                  length(distinct([for r in wh_records : r.availability_zone_id])) == length(wh_records) &&
                  alltrue([for r in wh_records :
                    contains(var.redshift_warehouse.supported_az_ids, r.availability_zone_id) &&
                    r.planning_status == "within_static_ceiling" &&
                    r.planned_remaining_ipv4 >= r.required_free_ipv4 && r.required_free_ipv4 >= wh_min_free &&
                    (wh_evr ? r.route_table_id == local.wh_s3.configured_warehouse_route_table_id && contains(local.wh_s3.configured_route_table_ids, r.route_table_id) : true)
                  ]) &&
                  (wh_evr || var.redshift_warehouse.s3_prefix_list_id != null ? var.redshift_warehouse.s3_prefix_list_id == local.wh_s3.prefix_list_id : true) &&
                (var.redshift_warehouse.endpoint_security_group_id == null ? true : wh_endpoint_sg == var.redshift_warehouse.endpoint_security_group_id), false)
              )
            ])
          ])
        ])
      ])
    ]), false)
    error_message = "Require exclusive Redshift selection, scoped warehouse subnets, supported AZs, reviewed free IP budgets and matching routing and SQL sources."
  }

  validation {
    condition = try(alltrue([
      for wh_reads in [toset([for b in local.wh_data : b.bucket_arn if try(contains(var.redshift_warehouse.read_bucket_arns, b.bucket_arn), false)])] : alltrue([
        for wh_sink_bucket in [try(local.wh_data[var.redshift_warehouse.sink.purpose].bucket_arn, null)] : alltrue([
          for wh_writes in [toset([for b in local.wh_data : b.bucket_arn if try(contains(var.redshift_warehouse.write_bucket_arns, b.bucket_arn), false)])] : (
            var.redshift_warehouse == null ? true : try(
              var.warehouse_identity_ref.permission_boundary_arn != null &&
              var.redshift_warehouse.namespace_kms_key_arn == var.warehouse_key_ref.keys["data"].key_arn &&
              var.redshift_warehouse.admin_secret_kms_key_arn == var.warehouse_key_ref.keys["security"].key_arn &&
              var.redshift_warehouse.bucket_kms_key_arns == toset([local.wh_data_key]) &&
              length(wh_reads) > 0 && wh_reads == var.redshift_warehouse.read_bucket_arns &&
              wh_writes == var.redshift_warehouse.write_bucket_arns &&
              toset(keys(var.redshift_warehouse.read_prefixes)) == wh_reads &&
              can(regex("^[a-z0-9][a-z0-9/_-]{0,198}/$", var.redshift_warehouse.write_prefix)) &&
              !strcontains(var.redshift_warehouse.write_prefix, "//") &&
              alltrue([for b, ps in var.redshift_warehouse.read_prefixes :
                length(ps) > 0 && alltrue([for p in ps :
                  can(regex("^[a-z0-9][a-z0-9/_=-]{0,198}/$", p)) && !strcontains(p, "//") &&
                  (!contains(wh_writes, b) || (!startswith(p, var.redshift_warehouse.write_prefix) && !startswith(var.redshift_warehouse.write_prefix, p)))
                ])
              ]) &&
            (var.redshift_warehouse.sink == null ? true : contains(var.redshift_warehouse.read_prefixes[wh_sink_bucket], var.redshift_warehouse.sink.prefix)), false)
          )
        ])
      ])
    ]), false)
    error_message = "Require the identity boundary, data and security keys, exact scoped COPY prefixes and disjoint UNLOAD paths."
  }

  validation {
    condition     = var.redshift_warehouse == null
    error_message = "M2a draft only. redshift_warehouse must remain null pending authorization."
  }
}

locals {
  # Candidate values (environment PR confirms):
  # - capacity: 8 RPU base is the smallest step above 4 that still serves dbt runs and
  #   BI concurrently; max caps the auto-scaling cost (dev 32, stg 64, prod 128).
  # - usage_limit: RPU-hours per month. dev/stg deactivate at the cap (hard cost
  #   stop); prod emits a metric and alerts instead of stopping reports.
  # - max_query_execution_seconds: dev/stg 30 min, prod 1 h (long nightly models).
  # - evr: dev two-AZ (cost, R5 reference), stg/prod three-AZ EVR on.
  # - backup_tier: backup_protection selects backup=standard (daily snapshots, 7/14/35
  #   days, prod monthly 365) on top of the native 24 h recovery points.
  redshift_matrix = {
    dev  = { base_rpu = 8, max_rpu = 32, rpu_hours = 150, breach = "deactivate", max_query = 1800, evr = false, backup_tier = "standard" }
    stg  = { base_rpu = 8, max_rpu = 64, rpu_hours = 400, breach = "deactivate", max_query = 1800, evr = true, backup_tier = "standard" }
    prod = { base_rpu = 16, max_rpu = 128, rpu_hours = 3000, breach = "emit-metric", max_query = 3600, evr = true, backup_tier = "standard" }
  }
  redshift_settings = local.redshift_matrix[var.scope.environment]
  wh_evr            = coalesce(try(var.redshift_warehouse.enhanced_vpc_routing, null), local.redshift_settings.evr)
  wh_rpu            = local.redshift_settings.base_rpu
  wh_min_free = !local.wh_evr ? 3 : (
    local.wh_rpu <= 8 ? 9 : local.wh_rpu <= 32 ? 13 : local.wh_rpu <= 64 ? 21 :
    local.wh_rpu <= 128 ? 37 : local.wh_rpu <= 256 ? 69 : local.wh_rpu <= 512 ? 133 : 261
  )
  wh_records = try({ for r in var.warehouse_network_reference.subnets : r.subnet_key => r
    if r.tier == "warehouse" && contains(keys(var.redshift_warehouse.subnets), r.subnet_key)
  }, {})
  wh_subnets = tomap({ for k, r in local.wh_records : k => { id = r.subnet_id, cidr_block = r.cidr_block, az_id = r.availability_zone_id } })
  wh_sources = try(tomap({ "eks-node" = var.warehouse_compute_reference.node_security_group_id }), null)
  wh_endpoint_sg = try(one(distinct([for e in local.wh_interfaces : one(e.security_group_ids)
    if e.private_dns_enabled && length(e.security_group_ids) == 1 && contains(e.security_group_ids, var.redshift_warehouse.endpoint_security_group_id)
  ])), null)
  wh_reads       = toset([for b in local.wh_data : b.bucket_arn if try(contains(var.redshift_warehouse.read_bucket_arns, b.bucket_arn), false)])
  wh_writes      = toset([for b in local.wh_data : b.bucket_arn if try(contains(var.redshift_warehouse.write_bucket_arns, b.bucket_arn), false)])
  wh_sink_bucket = try(local.wh_data[var.redshift_warehouse.sink.purpose].bucket_arn, null)
  wh_module      = try(module.redshift_warehouse["candidate"], null)
}

check "redshift_single_activation_path" {
  assert {
    condition     = !(var.redshift_warehouse != null && try(var.configuration.redshift_serverless, null) != null)
    error_message = "redshift_warehouse and configuration.redshift_serverless must not both be set; the parameterized module replaces the Closed Draft."
  }
}

module "redshift_warehouse" {
  source   = "../../../../modules/redshift_serverless_warehouse"
  for_each = var.redshift_warehouse == null ? {} : { candidate = var.redshift_warehouse }

  expected_scope = { environment = var.scope.environment, partition = var.scope.partition, region = var.scope.region, account_id = var.scope.account_id }
  name_prefix    = "${var.scope.project}-${var.scope.environment}"
  network = {
    vpc_id                            = local.wh_vpc
    subnets                           = local.wh_subnets
    supported_az_ids                  = each.value.supported_az_ids
    allowed_source_security_group_ids = local.wh_sources
    s3_prefix_list_id                 = each.value.s3_prefix_list_id == null ? null : try(local.wh_s3.prefix_list_id, null)
    endpoint_security_group_id        = local.wh_endpoint_sg
  }
  enhanced_vpc_routing = each.value.enhanced_vpc_routing == null ? local.redshift_settings.evr : each.value.enhanced_vpc_routing
  capacity             = { base_rpu = local.redshift_settings.base_rpu, max_rpu = local.redshift_settings.max_rpu }
  usage_limit          = { rpu_hours = local.redshift_settings.rpu_hours, period = "monthly", breach_action = local.redshift_settings.breach }
  encryption = {
    namespace_kms_key_arn    = local.wh_data_key
    admin_secret_kms_key_arn = try(var.warehouse_key_ref.keys["security"].key_arn, null)
  }
  permissions_boundary_arn = try(var.warehouse_identity_ref.permission_boundary_arn, null)
  data_access = {
    read_prefixes     = each.value.read_prefixes
    write_prefix      = each.value.write_prefix
    read_bucket_arns  = local.wh_reads
    write_bucket_arns = local.wh_writes
    kms_key_arns      = toset([local.wh_data_key])
  }
  max_query_execution_seconds = local.redshift_settings.max_query
  backup_tier                 = local.redshift_settings.backup_tier
}

output "redshift_warehouse_candidate" {
  value = { for k, m in module.redshift_warehouse : k => {
    warehouse_ref           = m.warehouse_ref
    data_access_contract    = m.data_access_contract
    namespace               = m.namespace
    workgroup               = m.workgroup
    topology                = m.topology
    security_exception      = m.security_exception
    bucket_policy_principal = m.bucket_policy_principal
  } }
}

output "warehouse_boundary_reference_candidate" {
  value = var.redshift_warehouse == null ? null : {
    schema_version                     = 1
    status                             = "BLOCKED"
    scope                              = var.scope
    vpc_id                             = local.wh_vpc
    security_group_id                  = local.wh_module.workgroup.security_group_id
    approved_source_security_group_ids = local.wh_sources
    warehouse_ref                      = local.wh_module.warehouse_ref
    endpoint_address                   = local.wh_module.workgroup.endpoint_address
    port                               = 5439
    client_tls_contract                = { port = 5439, server_tls_required = true, client_sslmode = "verify-full", ca_source = "AWS Redshift CA bundle" }
    enhanced_vpc_routing               = local.wh_module.topology.enhanced_vpc_routing
    security_exception                 = local.wh_module.security_exception
    activation_permitted               = false
  }
}

output "warehouse_data_sink_candidate" {
  value = local.wh_sink_bucket == null || try(local.wh_module.namespace.default_iam_role_arn, null) == null ? null : {
    scope                = var.scope
    schema_version       = 1
    status               = "BLOCKED"
    activation_permitted = false
    value = {
      bucket_arn    = local.wh_sink_bucket
      prefix        = var.redshift_warehouse.sink.prefix
      copy_role_arn = local.wh_module.namespace.default_iam_role_arn
    }
  }
}
