# route53_dns (pre-implementation, pass 9)

Public DNS for the viewer entry point on design page 1: Users -> Route 53 (DNS only) and
Users -> CloudFront (HTTPS 443). Route 53 is never on the request path. Nothing here has
been planned, applied or verified against AWS.

## Effective configuration

| Setting | Value | Source |
| --- | --- | --- |
| Hosted zone | created (`zone.create`) or existing (`zone.zone_id`) | Root Override, required |
| Zone `Name` tag | `<name_prefix>-r53-public`, `service = r53` | Module Fixed |
| Viewer records | A and AAAA alias to the distribution, CloudFront zone `Z2FDTNDATAQYW2` | Module Fixed (AWS fixed value) |
| Target health evaluation | false | Module Fixed (CloudFront alias targets do not support it) |
| ACM validation | CNAME, TTL 300, deduplicated by name, no overwrite | Module Fixed |
| CAA | `0 issue` for amazon.com, amazontrust.com, awstrust.com, amazonaws.com | Module Default; empty list disables it |
| Query logging | off | Module Default; a us-east-1 `/aws/route53/...` log group turns it on |
| DNSSEC | off | Module Default; created zone only, us-east-1 ECC_NIST_P256 key |

## Inputs and validation

- `expected_scope` and `name_prefix`: as in other modules.
- `zone`: exactly one of `create` and `zone_id`. The domain is lowercase with no
  trailing dot.
- `cloudfront_aliases`: names must lie inside `zone.domain`, and the target must be a
  `*.cloudfront.net` domain.
- `acm_validation_records`: CNAME only. Pass the certificate owner's
  `domain_validation_options`.
- `query_log_group_arn`: a same-account log group in us-east-1, under `/aws/route53/`.
- `dnssec.kms_key_arn`: a same-account key in us-east-1. DNSSEC is managed only for a
  zone this module creates.

## Outputs

- `zone_id`
- `name_servers`: delegated by the operator from the parent domain.
- `alias_fqdns`
- `validation_record_fqdns`: for `aws_acm_certificate_validation` in the root that owns
  the certificate.
- `dnssec_ds_record`: published in the parent zone by the operator.

## External prerequisites

- Domain registration and parent delegation are owned outside Terraform.
- The KMS key policy for DNSSEC (`dnssec-route53.amazonaws.com`) belongs to the KMS root.
- The query log group resource policy (`route53.amazonaws.com`) belongs to the
  observability root.
