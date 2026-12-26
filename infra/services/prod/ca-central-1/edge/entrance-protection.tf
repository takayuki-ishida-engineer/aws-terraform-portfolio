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
    condition     = var.entrance_protection == null ? true : !var.entrance_protection.enabled
    error_message = "The distribution starts disabled. Enabling it is a separate authorized change after the origin readback."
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
