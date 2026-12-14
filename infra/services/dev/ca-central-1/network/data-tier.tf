# Optional data tier owned by the network root, which owns every VPC route table
# (docs/architecture-v2.md, Revision 6: "The network Root owns routes"). Both inputs
# default to null, which creates nothing and keeps the committed DEV network unchanged.
#
# database_tier
#   Dedicated database subnets in two or more AZs with a route table that has the local
#   route only (no NAT, no internet, no endpoint routes). The RDS/Aurora DB subnet group
#   needs at least two AZs even for a single-AZ DEV instance (AWS RDS user guide,
#   "Working with a DB instance in a VPC"). CIDRs are environment-specific: keep real
#   values in untracked local.auto.tfvars; the module checks containment in the VPC CIDR.
#   DEV: 2 AZs, /24 each (headroom for one Aurora cluster or one RDS instance).
#   STG/PROD: the same 2 AZs (a third AZ only when the Region's AZ IDs and quotas are
#   confirmed). Cost: subnets and route tables have no charge.
#
# dynamodb_gateway_endpoint
#   Gateway endpoints have no hourly or data charge and keep DynamoDB traffic off the
#   NAT gateways (Amazon VPC user guide, "Gateway endpoints for Amazon DynamoDB"). The
#   policy is validated by the module: Allow only, same-account principals and tables
#   in this Region, item-level actions only. It attaches to every private route table
#   unless route_table_keys narrows it to selected AZs.

variable "database_tier" {
  description = "Dedicated database subnets keyed by a short purpose token (^[a-z][a-z0-9]{0,9}$), two or more AZs. null creates nothing."
  type = map(object({
    cidr_block        = string
    availability_zone = string
  }))
  default = null
}

# warehouse_tier (pass 10, R5 "[DB / DATA] Isolated DB tier and Redshift")
#   Isolated Redshift Serverless subnets, separate from the database tier so that RDS and
#   the warehouse keep separate route tables and IP headroom. No default route; only
#   the S3 gateway endpoint route (prefix list) is added when the vpc module has an S3
#   gateway endpoint, because enhanced VPC routing sends COPY/UNLOAD traffic through the
#   VPC. Reference CIDRs (R5, not allocated): 10.40.30.0/24 (a), 10.40.31.0/24 (b), and
#   10.40.32.0/24 (d) only for the 3-AZ EVR configuration. A /24 leaves far more than the
#   free IPs Redshift needs (EVR: 9 IPs at 8 RPU up to 69 at 256 RPU, /25; without EVR:
#   3 per subnet; docs.aws.amazon.com/redshift/latest/mgmt/serverless-usage-considerations.html).
#
# Every tier subnet is checked against the private, public, firewall and other tier
# CIDRs (reserved_cidrs) so an overlap fails at plan time.

variable "warehouse_tier" {
  description = "Isolated Redshift Serverless subnets keyed by a short token, two or more AZs (three for enhanced VPC routing). null creates nothing."
  type = map(object({
    cidr_block        = string
    availability_zone = string
  }))
  default = null
}

variable "dynamodb_gateway_endpoint" {
  description = "DynamoDB gateway endpoint: policy_json (validated by the module) and optional AZ filter for the private route tables. null creates nothing."
  type = object({
    policy_json = string
    # Empty set: every private route table of the vpc module.
    route_table_azs = optional(set(string), [])
  })
  default = null
}

locals {
  data_tier_scope = {
    environment = local.environment
    partition   = "aws"
    region      = local.region
    account_id  = var.aws_account_id
  }
  # Pass 10: CIDRs already in the VPC, for the tier overlap checks.
  vpc_reserved_cidrs = concat(
    [for s in values(var.private_subnets) : s.cidr_block],
    [for s in values(var.public_subnets) : s.cidr_block],
    var.inspection == null ? [] : [for s in values(var.inspection.firewall_subnets) : s.cidr_block],
  )
  database_tier_cidrs = var.database_tier == null ? [] : [for s in values(var.database_tier) : s.cidr_block]

  dynamodb_route_table_ids = var.dynamodb_gateway_endpoint == null ? [] : [
    for az, id in module.network.private_route_table_ids_by_az : id
    if length(var.dynamodb_gateway_endpoint.route_table_azs) == 0 || contains(var.dynamodb_gateway_endpoint.route_table_azs, az)
  ]
}

module "vpc_database_tier" {
  source   = "../../../../modules/vpc_database_tier"
  for_each = var.database_tier == null ? {} : { this = var.database_tier }

  expected_scope   = local.data_tier_scope
  name_prefix      = local.name_prefix
  vpc_id           = module.network.vpc_id
  vpc_cidr         = module.network.vpc_cidr
  database_subnets = each.value
  reserved_cidrs   = local.vpc_reserved_cidrs
}

module "vpc_warehouse_tier" {
  source   = "../../../../modules/vpc_database_tier"
  for_each = var.warehouse_tier == null ? {} : { this = var.warehouse_tier }

  expected_scope       = local.data_tier_scope
  name_prefix          = local.name_prefix
  purpose              = "warehouse"
  vpc_id               = module.network.vpc_id
  vpc_cidr             = module.network.vpc_cidr
  database_subnets     = each.value
  reserved_cidrs       = concat(local.vpc_reserved_cidrs, local.database_tier_cidrs)
  # The VPC gateway owns all S3 associations inline.
  gateway_endpoint_ids = []
}

module "dynamodb_gateway_endpoint" {
  source   = "../../../../modules/dynamodb_gateway_endpoint"
  for_each = var.dynamodb_gateway_endpoint == null ? {} : { this = var.dynamodb_gateway_endpoint }

  expected_scope  = local.data_tier_scope
  name_prefix     = local.name_prefix
  vpc_id          = module.network.vpc_id
  route_table_ids = toset(local.dynamodb_route_table_ids)
  policy_json     = each.value.policy_json
}

output "network_data_tier" {
  description = "Additive hand-off for the database root (database_access inputs). Does not change network / network_v2. Empty maps while the inputs are null."
  value = {
    interface_version   = 1
    vpc_id              = module.network.vpc_id
    database_subnet_ids = try(module.vpc_database_tier["this"].database_subnet_ids, {})
    database_subnet_azs = try(module.vpc_database_tier["this"].database_subnet_azs, {})
    database_route_table_id = try(module.vpc_database_tier["this"].route_table_id, null)
    database_subnet_az_ids  = try(module.vpc_database_tier["this"].database_subnet_az_ids, {})
    warehouse_subnet_ids    = try(module.vpc_warehouse_tier["this"].database_subnet_ids, {})
    warehouse_subnet_az_ids = try(module.vpc_warehouse_tier["this"].database_subnet_az_ids, {})
    warehouse_route_table_id = try(module.vpc_warehouse_tier["this"].route_table_id, null)
    dynamodb_endpoint_id    = try(module.dynamodb_gateway_endpoint["this"].endpoint_id, null)
    dynamodb_prefix_list_id = try(module.dynamodb_gateway_endpoint["this"].prefix_list_id, null)
  }
}

output "warehouse_s3_association_candidate" {
  value = {
    interface_version        = 1
    scope                    = module.context.scope
    vpc_id                   = module.network.vpc_id
    warehouse_route_table_id = try(module.vpc_warehouse_tier["this"].route_table_id, null)
    s3_endpoint_id           = try(module.network.endpoint_ids.gateway["s3"], null)
    association_requested    = (var.warehouse_tier != null && contains(keys(var.gateway_endpoints), "s3"))
    association_owner        = "network.module.network.aws_vpc_endpoint.gateway[\"s3\"].route_table_ids"
    activation_permitted     = false
  }
}
