# Pre-implementation (local branch asset, pass 10): REST API private integration over
# VPC Link V2 (Draw.io R5 "[API] Private REST integration / TLS"), composed from the
# Core REST API and Cognito authorizer of this root (module.api_gateway_rest,
# module.cognito_auth) and the platform root's private_ingress references.
#
# M2a: rest_private_integration must stay null, so nothing is created and the Core API
# root's reviewed resources and outputs are unchanged. local.environment selects the
# matrix row.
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
    # DUMMY / EXTERNAL INPUT: producer projections require independent B10 binding.
    network_ref = object({
      interface_version  = number
      scope              = object({ project = string, environment = string, partition = string, account_id = string, region = string })
      vpc_id             = string
      private_subnet_ids = map(string)
      public_subnet_ids  = map(string)
      subnet_az_ids      = object({ private = map(string) })
    })
    private_ingress_ref = object({
      interface_version                 = number
      scope                             = object({ environment = string, partition = string, account_id = string, region = string })
      vpc_id                            = string
      nlb_arn                           = string
      vpc_link_client_security_group_id = string
      private_subnet_ids                = map(string)
      backend_target_port               = number
    })
    vpc_link_subnet_keys = set(string)
    key_ref              = object({ keys = map(object({ key_arn = string, alias_name = string })) })
    waf_ref = optional(object({
      scope                = object({ project = string, environment = string, partition = string, account_id = string, region = string })
      regional_waf_acl_arn = string
    }))
    backend_hostname       = string
    client_certificate_arn = string
    origin_domain = optional(object({
      domain_name     = string
      certificate_arn = string
      storage_ref = object({
        scope   = object({ project = string, environment = string, partition = string, account_id = string, region = string })
        buckets = map(object({ bucket_name = string, bucket_arn = string }))
      })
      truststore_version                     = string
      ownership_verification_certificate_arn = optional(string)
    }))
    # Route table; null uses the default tiers below.
    routes = optional(map(object({ path = string, methods = set(string), scope = string })))
  })
  default = null
  validation {
    condition = try(alltrue([
      for rest_ingress in [try(var.rest_private_integration.private_ingress_ref, null)] : alltrue([
        for rest_network in [try(var.rest_private_integration.network_ref, null)] : alltrue([
          for rest_truststore in [try(var.rest_private_integration.origin_domain.storage_ref.buckets["mtls-truststore"], null)] : (
            var.rest_private_integration == null ? true : try(
              local.environment == "prod" && var.rest_private_integration.origin_domain != null &&
              var.rest_private_integration.waf_ref != null &&
              toset(keys(rest_ingress.private_subnet_ids)) == var.rest_private_integration.vpc_link_subnet_keys &&
              toset([for k in var.rest_private_integration.vpc_link_subnet_keys :
              rest_network.subnet_az_ids.private[k]]) == toset(["cac1-az1", "cac1-az2"]) &&
              var.rest_private_integration.client_certificate_arn != var.rest_private_integration.origin_domain.certificate_arn &&
              var.private_candidate != null &&
              var.private_candidate.network_vpc == rest_network.vpc_id &&
              var.private_candidate.ingress_vpc == rest_ingress.vpc_id &&
              var.private_candidate.regional_acl == var.rest_private_integration.waf_ref.regional_waf_acl_arn &&
              var.private_candidate.server_name == var.rest_private_integration.backend_hostname &&
              var.private_candidate.truststore_bucket == rest_truststore.bucket_name &&
              var.private_candidate.link_sg == rest_ingress.vpc_link_client_security_group_id &&
              var.private_candidate.az_by_key == tomap({ for k in var.rest_private_integration.vpc_link_subnet_keys : k => rest_network.subnet_az_ids.private[k] }) &&
              var.private_candidate.nlb_arn == rest_ingress.nlb_arn &&
              var.private_candidate.private_subnets == rest_ingress.private_subnet_ids &&
              var.private_candidate.backend_client_acm == var.rest_private_integration.client_certificate_arn &&
              var.private_candidate.server_acm == var.rest_private_integration.origin_domain.certificate_arn &&
            var.private_candidate.truststore_version == var.rest_private_integration.origin_domain.truststore_version, false)
          )
        ])
      ])
    ]), false)
    error_message = "The bound private API integration must match the independently received origin and ingress contracts."
  }
  validation {
    condition = var.rest_private_integration == null ? true : try(
    var.certificate_ref.certificate_arn == var.rest_private_integration.client_certificate_arn, false)
    error_message = "The stage takes only the certificate of the READY reference (certificate_ref)."
  }
  # PROD route inventory is defined by the single method/scope table below.
  validation {
    condition     = var.rest_private_integration == null ? true : var.rest_private_integration.routes == null
    error_message = "Only the reviewed PROD method/scope matrix is available."
  }
  validation {
    condition     = var.rest_private_integration == null
    error_message = "M2a draft only. rest_private_integration must remain null pending authorization."
  }
  validation {
    condition = try(alltrue([
      for rest_ingress in [try(var.rest_private_integration.private_ingress_ref, null)] : alltrue([
        for rest_network in [try(var.rest_private_integration.network_ref, null)] : (
          var.rest_private_integration == null ? true : try(
            rest_network.interface_version == 2 && rest_network.scope == local.rest_expected_scope &&
            rest_ingress.interface_version == 1 && rest_ingress.scope == local.rest_legacy_scope &&
            rest_ingress.vpc_id == rest_network.vpc_id &&
            can(regex("^vpc-([0-9a-f]{8}|[0-9a-f]{17})$", rest_network.vpc_id)) &&
            rest_ingress.backend_target_port == 8443 &&
            can(regex("^sg-([0-9a-f]{8}|[0-9a-f]{17})$", rest_ingress.vpc_link_client_security_group_id)) &&
            can(regex("^arn:aws:elasticloadbalancing:ca-central-1:${var.aws_account_id}:loadbalancer/net/[a-zA-Z0-9]([a-zA-Z0-9-]{0,30}[a-zA-Z0-9])?/[0-9a-f]{16}$", rest_ingress.nlb_arn)) &&
            alltrue([for key, id in rest_ingress.private_subnet_ids :
              rest_network.private_subnet_ids[key] == id && can(regex("^subnet-([0-9a-f]{8}|[0-9a-f]{17})$", id))
            ]) &&
            alltrue([for id in concat(values(rest_network.private_subnet_ids), values(rest_network.public_subnet_ids)) :
              can(regex("^subnet-([0-9a-f]{8}|[0-9a-f]{17})$", id))
            ]), false
          )
        )
      ])
    ]), false)
    error_message = "Network v2 and private ingress v1 must match scope, VPC and private subnet identities with a scoped NLB, client SG and target port 8443."
  }

  validation {
    condition = try(alltrue([
      for rest_network in [try(var.rest_private_integration.network_ref, null)] : (
        var.rest_private_integration == null ? true : try(
          length(var.rest_private_integration.vpc_link_subnet_keys) >= 2 &&
          length(distinct([for k in var.rest_private_integration.vpc_link_subnet_keys : rest_network.private_subnet_ids[k]])) == length(var.rest_private_integration.vpc_link_subnet_keys) &&
          length(distinct([for k in var.rest_private_integration.vpc_link_subnet_keys : rest_network.subnet_az_ids.private[k]])) == length(var.rest_private_integration.vpc_link_subnet_keys) &&
          alltrue([for k in var.rest_private_integration.vpc_link_subnet_keys :
            !contains(values(rest_network.public_subnet_ids), rest_network.private_subnet_ids[k]) &&
            contains(local.vpc_link_v2_az_ids["ca-central-1"], rest_network.subnet_az_ids.private[k])
          ]), false
        )
      )
    ]), false)
    error_message = "Select distinct private-only network keys with distinct subnet IDs and supported observed VPC Link AZ IDs."
  }

  validation {
    condition = var.rest_private_integration == null ? true : try(
      toset(keys(var.rest_private_integration.key_ref.keys)) == toset(["logs", "data", "ops", "security", "backup", "eks-secrets"]) &&
      length(distinct([for key in var.rest_private_integration.key_ref.keys : key.key_arn])) == 6 &&
      alltrue([for domain, key in var.rest_private_integration.key_ref.keys :
        can(regex("^arn:aws:kms:ca-central-1:${var.aws_account_id}:key/[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$", key.key_arn)) &&
        key.alias_name == "alias/${var.project}-${local.environment}-kms-${domain}"
      ]), false
    )
    error_message = "Supply six distinct same-scope CMK ARNs with the exact project and environment domain aliases."
  }

  validation {
    condition = var.rest_private_integration == null ? true : try(
      var.rest_private_integration.waf_ref == null ? var.rest_private_integration.origin_domain == null : (
        var.rest_private_integration.waf_ref.scope == local.rest_expected_scope &&
        can(regex("^arn:aws:wafv2:ca-central-1:${var.aws_account_id}:regional/webacl/[A-Za-z0-9_-]+/[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$", var.rest_private_integration.waf_ref.regional_waf_acl_arn))
      ), false
    )
    error_message = "A custom origin requires a same-scope Regional WAF reference. PROD requires it even for a stage-only candidate."
  }

  validation {
    condition = try(alltrue([
      for rest_truststore in [try(var.rest_private_integration.origin_domain.storage_ref.buckets["mtls-truststore"], null)] : (
        var.rest_private_integration == null ? true : var.rest_private_integration.origin_domain == null ? true : try(
          var.rest_private_integration.origin_domain.storage_ref.scope == local.rest_expected_scope &&
          can(regex("^[a-z0-9][a-z0-9.-]{1,61}[a-z0-9]$", rest_truststore.bucket_name)) &&
          !can(regex("(^xn--|^sthree-|^amzn-s3-demo-|[.][.]|[.]-|-[.]|^[0-9]+[.][0-9]+[.][0-9]+[.][0-9]+$|-s3alias$|--ol-s3$|[.]mrap$|--x-s3$|--table-s3$)", rest_truststore.bucket_name)) &&
          rest_truststore.bucket_arn == "arn:aws:s3:::${rest_truststore.bucket_name}" &&
          !can(regex("-(audit|data-raw|delivery-failures)$", rest_truststore.bucket_name)) &&
          alltrue([for purpose, b in var.rest_private_integration.origin_domain.storage_ref.buckets :
            b.bucket_name != rest_truststore.bucket_name && b.bucket_arn != rest_truststore.bucket_arn
            if contains(["audit", "data-raw", "delivery-failures"], purpose)
          ]) &&
          can(regex("^[^[:space:]*?]+$", var.rest_private_integration.origin_domain.truststore_version)) &&
          !contains(["null", "latest"], lower(var.rest_private_integration.origin_domain.truststore_version)), false
        )
      )
    ]), false)
    error_message = "Use the same-scope mtls-truststore bucket name and ARN with an explicit immutable object version."
  }
}

locals {
  rest_legacy_scope   = { environment = local.environment, partition = "aws", account_id = var.aws_account_id, region = "ca-central-1" }
  rest_expected_scope = merge(local.rest_legacy_scope, { project = var.project })
  rest_network        = try(var.rest_private_integration.network_ref, null)
  rest_ingress        = try(var.rest_private_integration.private_ingress_ref, null)
  rest_truststore     = try(var.rest_private_integration.origin_domain.storage_ref.buckets["mtls-truststore"], null)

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
  # Select by observed zone ID. Account-specific zone letters are not interchangeable.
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
    subnets = {
      for k in each.value.vpc_link_subnet_keys : k => {
        id    = each.value.network_ref.private_subnet_ids[k]
        az_id = each.value.network_ref.subnet_az_ids.private[k]
      }
    }
    security_group_ids = [each.value.private_ingress_ref.vpc_link_client_security_group_id]
    supported_az_ids   = local.vpc_link_v2_az_ids["ca-central-1"]
  }
  backend = {
    nlb_arn                = each.value.private_ingress_ref.nlb_arn
    hostname               = each.value.backend_hostname
    client_certificate_arn = var.certificate_ref.certificate_arn
  }
  routes = local.rest_private_default_routes
  stage = {
    name                   = local.environment
    throttling_rate_limit  = local.rest_private_row.rate
    throttling_burst_limit = local.rest_private_row.burst
    log_retention_days     = local.rest_private_row.log_days
    log_kms_key_arn        = each.value.key_ref.keys["logs"].key_arn
  }
  prod_origin_authorization = var.prod_origin_authorization == null ? null : {
    target            = var.prod_origin_authorization.target
    generation        = var.prod_origin_authorization.generation
    function_arn      = aws_lambda_function.origin_admission["prod"].qualified_arn
    config_sha256     = var.prod_origin_authorization.config_sha256
    key_fingerprints  = var.prod_origin_authorization.key_fingerprints
    identifier        = var.prod_origin_authorization.identifier
    acl_arn           = var.prod_origin_authorization.edge.arn
    acl_generation    = var.prod_origin_authorization.edge.generation
    acl_blocked       = var.prod_origin_authorization.edge.blocked
    create_domain     = var.prod_origin_authorization.create_domain
    stage_association = var.prod_origin_authorization.stage_association
  }
  regional_waf_acl_arn = try(each.value.waf_ref.regional_waf_acl_arn, null)
  origin_domain = each.value.origin_domain == null ? null : {
    domain_name                            = each.value.origin_domain.domain_name
    certificate_arn                        = each.value.origin_domain.certificate_arn
    ownership_verification_certificate_arn = each.value.origin_domain.ownership_verification_certificate_arn
    truststore_uri                         = "s3://${each.value.origin_domain.storage_ref.buckets["mtls-truststore"].bucket_name}/truststore.pem"
    truststore_version                     = each.value.origin_domain.truststore_version
    base_path                              = ""
  }
  tags = var.tags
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

output "api_reference_candidate" {
  description = "Unpublished API metadata for future scoped binding. No activation or receipt."
  value = {
    schema_version = 1
    status         = "BLOCKED"
    scope          = local.rest_expected_scope
    payload        = try(module.rest_private_integration["this"].api_reference_payload, null)
    stage_arn      = try(module.rest_private_integration["this"].stage.arn, null)
    origin         = try(module.rest_private_integration["this"].origin_domain, null)
  }
}
