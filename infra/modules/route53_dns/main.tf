# Public DNS for the viewer entry point (design page 1: Users -> Route 53, DNS only;
# Users -> CloudFront HTTPS 443). Route 53 is a global service; the zone and records
# are not Regional resources.

locals {
  zone_id = var.zone.create ? aws_route53_zone.this[0].zone_id : var.zone.zone_id

  # CloudFront's alias hosted zone ID is a fixed AWS value for every distribution
  # (docs.aws.amazon.com/Route53/latest/APIReference/API_AliasTarget.html).
  cloudfront_zone_id = "Z2FDTNDATAQYW2"

  alias_records = merge({}, [for k, a in var.cloudfront_aliases : merge(
    { "${k}-a" = merge(a, { type = "A" }) },
    a.ipv6_enabled ? { "${k}-aaaa" = merge(a, { type = "AAAA" }) } : {}
  )]...)

  # Several certificates (SANs) can share one validation record name.
  validation = { for r in var.acm_validation_records : trimsuffix(r.name, ".") => r... }
}

resource "aws_route53_zone" "this" {
  count   = var.zone.create ? 1 : 0
  name    = var.zone.domain
  comment = "Public zone for ${var.zone.domain} (managed by Terraform)"

  tags = {
    Name    = "${var.name_prefix}-r53-public"
    service = "r53"
  }
}

resource "aws_route53_record" "cloudfront" {
  for_each = local.alias_records
  zone_id  = local.zone_id
  name     = each.value.name
  type     = each.value.type

  # CloudFront alias targets do not support target health evaluation.
  alias {
    name                   = each.value.distribution_domain
    zone_id                = local.cloudfront_zone_id
    evaluate_target_health = false
  }
}

resource "aws_route53_record" "api_origin" {
  for_each = var.api_origin_aliases
  zone_id  = local.zone_id
  name     = each.value.name
  type     = "A"

  alias {
    name                   = each.value.regional_domain_name
    zone_id                = each.value.regional_zone_id
    evaluate_target_health = false
  }
}

resource "aws_route53_record" "acm_validation" {
  for_each        = local.validation
  zone_id         = local.zone_id
  name            = each.key
  type            = "CNAME"
  ttl             = 300
  records         = [one(distinct([for r in each.value : lower(trimsuffix(r.value, "."))]))]
  allow_overwrite = false
}

resource "aws_route53_record" "caa" {
  count   = length(var.caa_issuers) == 0 ? 0 : 1
  zone_id = local.zone_id
  name    = var.zone.domain
  type    = "CAA"
  ttl     = 3600
  records = [for i in var.caa_issuers : "0 issue \"${i}\""]
}

resource "aws_route53_query_log" "this" {
  count                    = var.query_log_group_arn == null ? 0 : 1
  zone_id                  = local.zone_id
  cloudwatch_log_group_arn = var.query_log_group_arn
}

resource "aws_route53_key_signing_key" "this" {
  count                      = var.dnssec == null ? 0 : 1
  hosted_zone_id             = local.zone_id
  key_management_service_arn = var.dnssec.kms_key_arn
  name                       = replace("${var.name_prefix}_ksk", "-", "_")
  status                     = "ACTIVE"
}

resource "aws_route53_hosted_zone_dnssec" "this" {
  count          = var.dnssec == null ? 0 : 1
  hosted_zone_id = aws_route53_key_signing_key.this[0].hosted_zone_id
  signing_status = "SIGNING"
}
