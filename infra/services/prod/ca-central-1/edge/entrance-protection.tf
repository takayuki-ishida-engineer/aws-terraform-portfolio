# The three public entrances of the PROD workload and their web ACLs:
#   viewer  CloudFront distribution -> Regional REST API domain with mutual TLS
#   api     the REST API stage itself, because its custom domain stays reachable
#   login   the Cognito user pool (managed login and token endpoint)
# Account takeover prevention (ATP) cannot protect a user pool and there is no own login
# form. Sign-in is covered by the login ACL, by MFA and by the threat protection of the
# user pool feature plan (api root, feature_plan).

variable "entrance_protection" {
  description = "Reviewed inputs of the public entrances. Certificates, stage and user pool are references from their own roots."
  type = object({
    viewer = object({ domain = string, certificate_arn = string })
    origin = object({ domain = string, client_certificate_arn = string })
    # An authenticated handoff from the already associated stage. No edge association.
    api = object({
      stage_arn             = string
      acl_arn               = string
      released_generation   = number
      origin_domain         = string
      certificate_version   = number
      association_sha256    = string
      release_sha256        = string
      retained_distribution = optional(string)
    })
    login = object({
      user_pool_arns            = set(string)
      requests_per_five_minutes = optional(number, 1000)
      sensitive_paths           = map(object({ path_prefix = string, limit = number, window_seconds = optional(number, 300) }))
    })
    logs_key_arn   = string
    log_bucket_arn = string
    bot_control    = optional(bool, true)
    api_security   = optional(bool, false)
    enabled        = optional(bool, false)
  })
  default = null

  validation {
    condition     = var.entrance_protection == null
    error_message = "M2a draft only. entrance_protection must remain null pending authorization."
  }
  validation {
    condition     = var.entrance_protection == null ? true : try(var.origin_certificate_ref.certificate_arn == var.entrance_protection.origin.client_certificate_arn, false)
    error_message = "The distribution takes only the certificate of the READY reference (origin_certificate_ref)."
  }
  validation {
    condition = var.entrance_protection == null ? true : try(
      var.api_emergency != null &&
      var.entrance_protection.api.origin_domain == var.entrance_protection.origin.domain &&
      var.entrance_protection.api.certificate_version == var.origin_certificate_ref.parameter_version &&
      can(regex("^arn:aws:apigateway:ca-central-1::/restapis/[a-z0-9]{10}/stages/prod$", var.entrance_protection.api.stage_arn)) &&
      can(regex("^arn:aws:wafv2:ca-central-1:${var.scope.account_id}:regional/webacl/${var.scope.project}-prod-waf-api/[0-9a-f-]{36}$", var.entrance_protection.api.acl_arn)) &&
      can(regex("^[a-f0-9]{64}$", var.entrance_protection.api.association_sha256)) &&
      can(regex("^[a-f0-9]{64}$", var.entrance_protection.api.release_sha256)) &&
      (var.api_emergency.guard.blocked ?
        (var.entrance_protection.api.released_generation < var.api_emergency.guard.generation &&
          can(regex("^E[A-Z0-9]{7,31}$", var.entrance_protection.api.retained_distribution))) :
        (var.entrance_protection.api.released_generation == var.api_emergency.guard.generation &&
          var.entrance_protection.api.release_sha256 == var.api_emergency.guard.release_sha256)
      ), false
    )
    error_message = "Require the matching authorized stage and origin readback. During a stop only a retained distribution may remain."
  }
  validation {
    condition     = var.entrance_protection == null ? true : !var.entrance_protection.enabled
    error_message = "The distribution starts disabled. Enabling it is a separate authorized change after the origin readback."
  }
}

# What a consumer may use: a certificate whose switch was approved and recorded. The
# rotation prints this object (chain.reference in ops/lambdas/certificate_rotation).
variable "origin_certificate_ref" {
  description = "Reference of the origin-client certificate: receipt of the approved switch with the exact version of the reference parameter. Null blocks the consumer."
  type = object({
    status            = string
    section           = string
    certificate_arn   = string
    parameter_name    = string
    parameter_version = number
    receipt_sha256    = string
    not_after         = string
  })
  default = null

  validation {
    condition = var.origin_certificate_ref == null ? true : try(
      var.origin_certificate_ref.status == "READY" && var.origin_certificate_ref.section == "origin-client" &&
      can(regex("^arn:aws:acm:us-east-1:${var.scope.account_id}:certificate/[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}$", var.origin_certificate_ref.certificate_arn)) &&
      !endswith(var.origin_certificate_ref.certificate_arn, "/00000000-0000-0000-0000-000000000000") &&
      var.origin_certificate_ref.parameter_name == "/${var.scope.project}/prod/ca-central-1/pki/origin-client-certificate-arn" &&
      var.origin_certificate_ref.parameter_version >= 2 && floor(var.origin_certificate_ref.parameter_version) == var.origin_certificate_ref.parameter_version &&
      can(regex("^[0-9a-f]{64}$", var.origin_certificate_ref.receipt_sha256)) && can(timeadd(var.origin_certificate_ref.not_after, "0s")), false
    )
    error_message = "The reference must be READY, name this section, account and Region, a real certificate, the exact parameter with version 2 or later and the receipt digest."
  }
}

# Independent ACL input. The verifier must authenticate the generation record before planning.
variable "api_emergency" {
  type = object({
    guard = object({
      generation          = number
      observed_generation = number
      blocked             = bool
      release_sha256      = optional(string)
    })
    guard_sha256              = string
    logs_key_arn              = string
    requests_per_five_minutes = optional(number, 2000)
    sensitive_paths           = optional(map(object({ path_prefix = string, limit = number, window_seconds = optional(number, 300) })), {})
  })
  default = null
  validation {
    condition     = var.api_emergency == null
    error_message = "Closed draft. The API ACL requires separate authorization."
  }
  validation {
    condition = var.api_emergency == null ? true : try(
      var.api_emergency.guard.blocked != null &&
      can(regex("^[a-f0-9]{64}$", var.api_emergency.guard_sha256)) &&
      var.api_emergency.logs_key_arn != null, false
    )
    error_message = "The edge State requires the protected generation and a scoped logging key."
  }
}

locals {
  entrance = var.entrance_protection == null ? {} : { this = var.entrance_protection }
  entrance_names = setunion(
    var.entrance_protection == null ? toset([]) : toset(["viewer", "login"]),
    var.api_emergency == null ? toset([]) : toset(["api"])
  )
}

module "waf_protection" {
  source   = "../../../../modules/waf_protection"
  for_each = local.entrance_names

  scope                     = module.context.scope
  purpose                   = each.key
  api_guard                 = each.key == "api" ? var.api_emergency.guard : null
  resource_arns             = each.key == "login" ? var.entrance_protection.login.user_pool_arns : toset([])
  viewer_host               = each.key == "viewer" ? var.entrance_protection.viewer.domain : null
  requests_per_five_minutes = each.key == "login" ? var.entrance_protection.login.requests_per_five_minutes : try(var.api_emergency.requests_per_five_minutes, 2000)
  sensitive_paths           = each.key == "login" ? var.entrance_protection.login.sensitive_paths : try(var.api_emergency.sensitive_paths, {})
  bot_control               = each.key == "api" ? null : (var.entrance_protection.bot_control ? { inspection_level = "COMMON" } : null)
  api_security              = each.key == "viewer" ? var.entrance_protection.api_security : false
  logs                      = { kms_key_arn = each.key == "viewer" ? null : (each.key == "api" ? var.api_emergency.logs_key_arn : var.entrance_protection.logs_key_arn) }
}

# Independent output. No distribution, domain, DNS record or stage is needed to create the ACL.
output "api_emergency_acl" {
  value = var.api_emergency == null ? null : {
    module       = "module.waf_protection[\"api\"]"
    state_key    = local.state_key_candidate
    scope        = var.scope
    arn          = module.waf_protection["api"].web_acl_arn
    id           = element(reverse(split("/", module.waf_protection["api"].web_acl_arn)), 0)
    generation   = var.api_emergency.guard.generation
    guard_sha256 = var.api_emergency.guard_sha256
    blocked      = var.api_emergency.guard.blocked
    rules        = module.waf_protection["api"].rule_order
  }
}

module "api_edge_distribution" {
  source   = "../../../../modules/api_edge_distribution"
  for_each = local.entrance

  scope          = module.context.scope
  viewer         = each.value.viewer
  origin         = each.value.origin
  web_acl_arn    = module.waf_protection["viewer"].web_acl_arn
  log_bucket_arn = each.value.log_bucket_arn
  enabled        = each.value.enabled
}

output "entrance_protection_candidate" {
  description = "Configured entrances. Associations and answers still need a readback."
  value = var.entrance_protection == null ? null : {
    status               = "BLOCKED"
    activation_permitted = false
    distribution         = module.api_edge_distribution["this"].distribution
    web_acls             = { for k, m in module.waf_protection : k => { arn = m.web_acl_arn, log_group_name = m.log_group_name, rules = m.rule_order } }
  }
  precondition {
    condition = var.entrance_protection == null ? true : try(
      var.entrance_protection.api.acl_arn == module.waf_protection["api"].web_acl_arn &&
      (var.api_emergency.guard.blocked ?
        module.api_edge_distribution["this"].distribution.id == var.entrance_protection.api.retained_distribution : true
      ), false
    )
    error_message = "Stop publication on an ACL mismatch or a changed distribution during an emergency."
  }
  precondition {
    condition     = try(length(var.route53_dns.viewer_names), 0) == 0 || var.entrance_protection != null
    error_message = "The public viewer must never fall back to the fixture distribution."
  }
}
