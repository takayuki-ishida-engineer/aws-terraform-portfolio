# Pre-implementation (local branch asset, pass 9): public DNS for the viewer entry point
# (infra/modules/route53_dns). Design page 1: Users -> Route 53 (DNS only) and
# Users -> CloudFront (HTTPS 443) -> REST API.
#
# M2a: route53_dns must stay null, so nothing is created and the Closed Draft activation
# of this root (configuration = null; the CloudFront and WAF fixtures) is unchanged.
#
# DUMMY / EXTERNAL INPUT: certificate and Regional origin metadata need trusted binding.
# The viewer target comes only from this root: the protected distribution of entrance-protection.tf. The composition stands in
# while that input is null, and it accepts only the synthetic fixture.

variable "route53_dns" {
  description = "Public zone, CloudFront viewer aliases, ACM validation records, CAA, optional query logging and DNSSEC. null creates nothing."
  type = object({
    zone = object({
      domain  = string
      create  = optional(bool, false)
      zone_id = optional(string)
    })
    viewer_names = list(string)
    api_origin_ref = optional(object({
      scope = object({ project = string, environment = string, partition = string, account_id = string, region = string })
      origin = object({
        domain_name          = string
        regional_domain_name = string
        regional_zone_id     = string
      })
    }))
    acm_validation_records = optional(list(object({
      name  = string
      type  = string
      value = string
    })), [])
    caa_issuers         = optional(list(string))
    query_log_group_arn = optional(string)
    dnssec_kms_key_arn  = optional(string)
  })
  default = null

  validation {
    condition     = var.route53_dns == null
    error_message = "M2a draft only. route53_dns must remain null until activation of the edge root is separately approved."
  }
  validation {
    condition = var.route53_dns == null ? true : try(
      length(distinct(var.route53_dns.viewer_names)) == length(var.route53_dns.viewer_names) &&
      length(distinct([for n in var.route53_dns.viewer_names : replace(n, ".", "-")])) == length(var.route53_dns.viewer_names), false
    )
    error_message = "Viewer names and their dot-to-hyphen record keys must be unique."
  }
  validation {
    condition = var.route53_dns == null ? true : var.route53_dns.api_origin_ref == null ? true : try(
      var.route53_dns.api_origin_ref.scope == var.scope &&
      can(regex("^([a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?[.])+[a-z]{2,63}$", var.route53_dns.api_origin_ref.origin.domain_name)) &&
      can(regex("^[a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?[.]execute-api[.]${var.scope.region}[.]amazonaws[.]com$", var.route53_dns.api_origin_ref.origin.regional_domain_name)) &&
      can(regex("^Z[0-9A-Z]{1,31}$", var.route53_dns.api_origin_ref.origin.regional_zone_id)), false
    )
    error_message = "The API origin must supply the same scope, custom domain, Regional endpoint and hosted zone ID."
  }
}

locals {
  composed_distribution  = module.composition.candidate_resources.cloudfront_distribution
  protected_distribution = one([for m in module.api_edge_distribution : m.distribution])
  viewer_distribution = {
    distribution_id             = local.protected_distribution == null ? local.composed_distribution.distribution_id : local.protected_distribution.id
    distribution_domain_name    = local.protected_distribution == null ? local.composed_distribution.distribution_domain_name : local.protected_distribution.domain_name
    distribution_hosted_zone_id = local.protected_distribution == null ? local.composed_distribution.distribution_hosted_zone_id : local.protected_distribution.hosted_zone_id
    distribution_ipv6_enabled   = local.protected_distribution == null ? local.composed_distribution.distribution_ipv6_enabled : false
    viewer_aliases              = local.protected_distribution == null ? local.composed_distribution.viewer_aliases : local.protected_distribution.aliases
  }
  # Environment matrix: DNSSEC is a PROD design default (stronger integrity for the
  # public name, at the cost of a KMS key and DS delegation); DEV and STG keep it off
  # unless a key is supplied. Change condition: the parent zone supports DS records.
  route53_dnssec_default = { dev = false, stg = false, prod = true }
}

module "route53_dns" {
  source   = "../../../../modules/route53_dns"
  for_each = var.route53_dns == null ? {} : { public = var.route53_dns }

  expected_scope = { environment = var.scope.environment, partition = var.scope.partition, region = var.scope.region, account_id = var.scope.account_id }
  name_prefix    = "${var.scope.project}-${var.scope.environment}"
  zone           = each.value.zone
  cloudfront_aliases = {
    for n in each.value.viewer_names : replace(n, ".", "-") => {
      name                = n
      distribution_domain = local.viewer_distribution.distribution_domain_name
      ipv6_enabled        = false
    }
  }
  api_origin_aliases = each.value.api_origin_ref == null ? {} : {
    regional-rest = {
      name                 = each.value.api_origin_ref.origin.domain_name
      regional_domain_name = each.value.api_origin_ref.origin.regional_domain_name
      regional_zone_id     = each.value.api_origin_ref.origin.regional_zone_id
    }
  }
  acm_validation_records = each.value.acm_validation_records
  caa_issuers            = each.value.caa_issuers == null ? ["amazon.com", "amazontrust.com", "awstrust.com", "amazonaws.com"] : each.value.caa_issuers
  query_log_group_arn    = each.value.query_log_group_arn
  dnssec                 = each.value.dnssec_kms_key_arn == null ? null : { kms_key_arn = each.value.dnssec_kms_key_arn }
}

check "route53_dnssec_matrix" {
  assert {
    condition     = var.route53_dns == null || !local.route53_dnssec_default[var.scope.environment] || try(var.route53_dns.dnssec_kms_key_arn, null) != null
    error_message = "The environment matrix expects DNSSEC here; supply dnssec_kms_key_arn or record the exception."
  }
}

output "preimpl_route53_dns" {
  value = { for k, m in module.route53_dns : k => { zone_id = m.zone_id, name_servers = m.name_servers, alias_fqdns = m.alias_fqdns, api_origin_alias_fqdns = m.api_origin_alias_fqdns, validation_record_fqdns = m.validation_record_fqdns, dnssec_ds_record = m.dnssec_ds_record } }
  precondition {
    condition = var.route53_dns == null ? true : length(var.route53_dns.viewer_names) == 0 ? true : try(
      trimspace(local.viewer_distribution.distribution_id) != "" &&
      trimspace(local.viewer_distribution.distribution_domain_name) != "" &&
      local.viewer_distribution.distribution_hosted_zone_id == "Z2FDTNDATAQYW2" &&
      local.viewer_distribution.distribution_ipv6_enabled == false &&
      toset(local.viewer_distribution.viewer_aliases) == toset(var.route53_dns.viewer_names), false
    )
    error_message = "Viewer aliases must match the composed IPv4 CloudFront distribution, domain and hosted zone."
  }
}

output "dns_reference_candidate" {
  value = {
    schema_version         = 1
    status                 = "BLOCKED"
    scope                  = module.context.scope
    zone_id                = try(module.route53_dns["public"].zone_id, null)
    query_log_group_arn    = try(var.route53_dns.query_log_group_arn, null)
    viewer_alias_fqdns     = try(module.route53_dns["public"].alias_fqdns, {})
    api_origin_alias_fqdns = try(module.route53_dns["public"].api_origin_alias_fqdns, {})
  }
}
