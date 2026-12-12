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
    # network root output network_data_tier.warehouse_subnet_ids / _az_ids, plus CIDRs.
    subnets                           = map(object({ id = string, cidr_block = string, az_id = string }))
    supported_az_ids                  = set(string)
    allowed_source_security_group_ids = map(string)
    s3_prefix_list_id                 = optional(string)
    endpoint_security_group_id        = optional(string)
    namespace_kms_key_arn             = string
    admin_secret_kms_key_arn          = string
    read_bucket_arns                  = set(string)
    write_bucket_arns                 = optional(set(string), [])
    bucket_kms_key_arns               = set(string)
    # Optional override of the matrix topology (for example a DEV three-AZ rehearsal).
    enhanced_vpc_routing = optional(bool)
  })
  default = null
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
    vpc_id                            = each.value.vpc_id
    subnets                           = each.value.subnets
    supported_az_ids                  = each.value.supported_az_ids
    allowed_source_security_group_ids = each.value.allowed_source_security_group_ids
    s3_prefix_list_id                 = each.value.s3_prefix_list_id
    endpoint_security_group_id        = each.value.endpoint_security_group_id
  }
  enhanced_vpc_routing = each.value.enhanced_vpc_routing == null ? local.redshift_settings.evr : each.value.enhanced_vpc_routing
  capacity             = { base_rpu = local.redshift_settings.base_rpu, max_rpu = local.redshift_settings.max_rpu }
  usage_limit          = { rpu_hours = local.redshift_settings.rpu_hours, period = "monthly", breach_action = local.redshift_settings.breach }
  encryption = {
    namespace_kms_key_arn    = each.value.namespace_kms_key_arn
    admin_secret_kms_key_arn = each.value.admin_secret_kms_key_arn
  }
  data_access = {
    read_bucket_arns  = each.value.read_bucket_arns
    write_bucket_arns = each.value.write_bucket_arns
    kms_key_arns      = each.value.bucket_kms_key_arns
  }
  max_query_execution_seconds = local.redshift_settings.max_query
  backup_tier                 = local.redshift_settings.backup_tier
}

output "redshift_warehouse_candidate" {
  value = { for k, m in module.redshift_warehouse : k => {
    namespace               = m.namespace
    workgroup               = m.workgroup
    topology                = m.topology
    security_exception      = m.security_exception
    bucket_policy_principal = m.bucket_policy_principal
  } }
}
