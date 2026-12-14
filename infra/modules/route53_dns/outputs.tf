output "zone_id" {
  description = "Hosted zone ID (created or given)."
  value       = local.zone_id
}

output "name_servers" {
  description = "Name servers to delegate from the parent domain (operator step). Empty for an existing zone."
  value       = var.zone.create ? aws_route53_zone.this[0].name_servers : []
}

output "alias_fqdns" {
  description = "Viewer names aliased to CloudFront, per alias key."
  value       = { for k, a in var.cloudfront_aliases : k => a.name }
}

output "validation_record_fqdns" {
  description = "Validation record FQDNs for aws_acm_certificate_validation in the certificate owner's root."
  value       = [for r in aws_route53_record.acm_validation : r.fqdn]
}

output "dnssec_ds_record" {
  description = "DS record to publish in the parent zone when DNSSEC is on (operator step)."
  value       = var.dnssec == null ? null : aws_route53_key_signing_key.this[0].ds_record
}

output "api_origin_alias_fqdns" {
  description = "Regional REST custom domain record names by origin key."
  value       = { for key, record in aws_route53_record.api_origin : key => record.fqdn }
}
