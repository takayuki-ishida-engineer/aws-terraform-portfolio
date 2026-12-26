locals {
  region      = "ca-central-1"
  environment = "prod"
  # Names and tags follow docs/deployment-configuration.md sections 4 and 5.
  name_prefix = "${var.project}-${local.environment}"
  default_tags = {
    project = var.project
    env     = local.environment
    managed = "terraform"
  }
}
module "network" {
  source          = "../../../../modules/vpc"
  providers       = { aws = aws }
  name_prefix     = local.name_prefix
  vpc_cidr        = var.vpc_cidr
  private_subnets = var.private_subnets
  public_subnets  = var.public_subnets
  tags            = var.tags
  private_routing = { mode = "per_az", nat = var.nat }
  expected_scope = {
    partition  = "aws"
    region     = local.region
    account_id = var.aws_account_id
  }
  gateway_endpoints           = var.gateway_endpoints
  warehouse_s3_route_table_id = var.warehouse_tier != null && contains(keys(var.gateway_endpoints), "s3") ? module.vpc_warehouse_tier["this"].route_table_id : null
  # Fixed for PROD: an endpoint without a named binding admits only principals of this account.
  interface_endpoints = var.interface_endpoints == null ? null : merge(var.interface_endpoints, { account_perimeter = true })
  # Required protected bootstrap; no direct NAT fallback or operational receipt.
  inspection = var.inspection
}
