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
    api = object({
      stage_arns                = set(string)
      requests_per_five_minutes = optional(number, 2000)
      sensitive_paths           = optional(map(object({ path_prefix = string, limit = number, window_seconds = optional(number, 300) })), {})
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

locals {
  entrance       = var.entrance_protection == null ? {} : { this = var.entrance_protection }
  entrance_names = var.entrance_protection == null ? toset([]) : toset(["viewer", "api", "login"])
}

module "waf_protection" {
  source   = "../../../../modules/waf_protection"
  for_each = local.entrance_names

  scope   = module.context.scope
  purpose = each.key
  resource_arns = (
    each.key == "api" ? var.entrance_protection.api.stage_arns :
    each.key == "login" ? var.entrance_protection.login.user_pool_arns : toset([])
  )
  viewer_host               = each.key == "viewer" ? var.entrance_protection.viewer.domain : null
  requests_per_five_minutes = each.key == "login" ? var.entrance_protection.login.requests_per_five_minutes : var.entrance_protection.api.requests_per_five_minutes
  sensitive_paths           = each.key == "login" ? var.entrance_protection.login.sensitive_paths : var.entrance_protection.api.sensitive_paths
  # The stage behind the distribution sees only edge addresses, so bots are judged at the viewer and login entrances.
  bot_control  = var.entrance_protection.bot_control && each.key != "api" ? { inspection_level = "COMMON" } : null
  api_security = var.entrance_protection.api_security && each.key == "viewer"
  logs         = { kms_key_arn = each.key == "viewer" ? null : var.entrance_protection.logs_key_arn }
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
}
