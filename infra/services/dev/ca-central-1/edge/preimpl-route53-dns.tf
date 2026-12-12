# Pre-implementation (local branch asset, pass 9): public DNS for the viewer entry point
# (infra/modules/route53_dns). Design page 1: Users -> Route 53 (DNS only) and
# Users -> CloudFront (HTTPS 443) -> REST API.
#
# M2a: route53_dns must stay null, so nothing is created and the Closed Draft activation
# of this root (configuration = null; the CloudFront and WAF fixtures) is unchanged.
#
# Connection: the distribution domain and the us-east-1 CloudFront certificate's
# validation records come from this root's CloudFront and certificate owners once
# activated; until then they are environment inputs and are never invented.

variable "route53_dns" {
  description = "Public zone, CloudFront viewer aliases, ACM validation records, CAA, optional query logging and DNSSEC. null creates nothing."
  type = object({
    zone = object({
      domain  = string
      create  = optional(bool, false)
      zone_id = optional(string)
    })
    viewer_names        = list(string)
    distribution_domain = string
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
}

locals {
  # Environment matrix: DNSSEC is a PROD design default (stronger integrity for the
  # public name, at the cost of a KMS key and DS delegation); DEV and STG keep it off
  # unless a key is supplied. Change condition: the parent zone supports DS records.
  route53_dnssec_default = { dev = false, stg = false, prod = true }
}

module "route53_dns" {
  source   = "../../../../modules/route53_dns"
  for_each = var.route53_dns == null ? {} : { public = var.route53_dns }

  expected_scope         = { environment = var.scope.environment, partition = var.scope.partition, region = var.scope.region, account_id = var.scope.account_id }
  name_prefix            = "${var.scope.project}-${var.scope.environment}"
  zone                   = each.value.zone
  cloudfront_aliases     = { for n in each.value.viewer_names : replace(n, ".", "-") => { name = n, distribution_domain = each.value.distribution_domain } }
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
  value = { for k, m in module.route53_dns : k => { zone_id = m.zone_id, name_servers = m.name_servers, alias_fqdns = m.alias_fqdns, validation_record_fqdns = m.validation_record_fqdns, dnssec_ds_record = m.dnssec_ds_record } }
}
