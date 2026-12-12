# Pre-implementation (local branch asset, pass 10): REST API private integration over
# VPC Link V2 (Draw.io R5 "[API] Private REST integration / TLS"), composed from the
# Core REST API and Cognito authorizer of this root (module.api_gateway_rest,
# module.cognito_auth) and the platform root's private_ingress references.
#
# M2a: rest_private_integration must stay null, so nothing is created and the Core API
# root's reviewed resources and outputs are unchanged. The materializer copies this file
# into the STG and PROD roots, where local.environment selects the matrix row.
#
# Cognito (R5 "[ACCESS] Cognito application authentication"): the Core cognito_auth
# module already fixes the public app client (no secret), authorization code only
# (implicit flow off), token revocation on, Managed Login v2 with branding, the HTTPS
# callback allowlist (loopback only by an explicit DEV opt-in) and a configurable
# mfa_configuration (ON | OPTIONAL). PKCE S256 is enforced by the client: Cognito checks
# code_verifier against the code_challenge when one was sent, and no user pool setting
# that requires PKCE is documented (using-pkce-in-authorization-code.html, checked
# 2026-12-12). The scope tiers read / write / admin are environment values of
# var.scopes and var.approved_scope_names (candidate in pass10-fulfillment.md); this
# file only requires that every route scope is approved. Identity Pool and M2M client
# credentials are not used: no browser AWS credentials and no machine client exist.

variable "rest_private_integration" {
  description = "REST private integration inputs (platform root private_ingress and network outputs, certificates, WAF). null creates nothing."
  type = object({
    vpc_link_subnets       = map(object({ id = string, az_id = string }))
    vpc_link_client_sg_id  = string
    nlb_arn                = string
    backend_hostname       = string
    client_certificate_arn = string
    log_kms_key_arn        = string
    regional_waf_acl_arn   = optional(string)
    origin_domain = optional(object({
      domain_name                            = string
      certificate_arn                        = string
      truststore_uri                         = string
      truststore_version                     = string
      ownership_verification_certificate_arn = optional(string)
    }))
    # Route table; null uses the default tiers below.
    routes = optional(map(object({ path = string, methods = set(string), scope = string })))
  })
  default = null
  validation {
    condition     = var.rest_private_integration == null
    error_message = "M2a draft only. rest_private_integration must remain null pending authorization."
  }
}

locals {
  # Design matrix (pass 10). Throttling is per stage and per account Region quota
  # (10,000 rps account default); DEV is kept low to bound cost and abuse, PROD leaves
  # headroom under the account quota. Log retention follows the observability policy
  # (30 / 90 / 365 days).
  rest_private_matrix = {
    dev  = { rate = 50, burst = 100, log_days = 30 }
    stg  = { rate = 200, burst = 400, log_days = 90 }
    prod = { rate = 1000, burst = 2000, log_days = 365 }
  }
  rest_private_row = local.rest_private_matrix[local.environment]

  # AWS published VPC link V2 AZ IDs (apigateway-vpc-links-v2.html, checked 2026-12-12).
  # ca-central-1d (cac1-az4) is not listed, so the link uses the a/b subnets only.
  vpc_link_v2_az_ids = { "ca-central-1" = ["cac1-az1", "cac1-az2"] }

  # Default scope tiers. <identifier> is the Cognito resource server identifier.
  rest_private_identifier = module.cognito_auth.authentication.resource_server_identifier
  rest_private_default_routes = {
    api-read  = { path = "api/{proxy+}", methods = ["GET", "HEAD"], scope = "${local.rest_private_identifier}/read" }
    api-write = { path = "api/{proxy+}", methods = ["POST", "PUT", "PATCH", "DELETE"], scope = "${local.rest_private_identifier}/write" }
    admin     = { path = "admin/{proxy+}", methods = ["GET", "POST", "PUT", "PATCH", "DELETE"], scope = "${local.rest_private_identifier}/admin" }
  }
}

data "aws_api_gateway_resource" "rest_root" {
  for_each    = var.rest_private_integration == null ? {} : { this = true }
  rest_api_id = module.api_gateway_rest.rest_core.rest_api_id
  path        = "/"
}

module "rest_private_integration" {
  source   = "../../../../modules/api_gateway_rest_private"
  for_each = var.rest_private_integration == null ? {} : { this = var.rest_private_integration }

  expected_scope = { environment = local.environment, partition = "aws", region = "ca-central-1", account_id = var.aws_account_id }
  name_prefix    = local.name_prefix
  rest_core = {
    rest_api_id            = module.api_gateway_rest.rest_core.rest_api_id
    root_resource_id       = data.aws_api_gateway_resource.rest_root["this"].id
    authorizer_id          = module.api_gateway_rest.rest_core.authorizer_id
    approved_custom_scopes = module.api_gateway_rest.rest_core.approved_custom_scopes
  }
  vpc_link = {
    subnets            = each.value.vpc_link_subnets
    security_group_ids = [each.value.vpc_link_client_sg_id]
    supported_az_ids   = local.vpc_link_v2_az_ids["ca-central-1"]
  }
  backend = {
    nlb_arn                = each.value.nlb_arn
    hostname               = each.value.backend_hostname
    client_certificate_arn = each.value.client_certificate_arn
  }
  routes = each.value.routes == null ? local.rest_private_default_routes : each.value.routes
  stage = {
    name                   = local.environment
    throttling_rate_limit  = local.rest_private_row.rate
    throttling_burst_limit = local.rest_private_row.burst
    log_retention_days     = local.rest_private_row.log_days
    log_kms_key_arn        = each.value.log_kms_key_arn
  }
  regional_waf_acl_arn = each.value.regional_waf_acl_arn
  origin_domain        = each.value.origin_domain
  tags                 = var.tags
}

output "rest_private_integration" {
  description = "VPC link, stage, origin domain and route contract. Empty while the input is null."
  value = { for k, m in module.rest_private_integration : k => {
    vpc_link_id          = m.vpc_link_id
    stage                = m.stage
    origin_domain        = m.origin_domain
    route_contract       = m.route_contract
    backend_requirements = m.backend_requirements
  } }
}
