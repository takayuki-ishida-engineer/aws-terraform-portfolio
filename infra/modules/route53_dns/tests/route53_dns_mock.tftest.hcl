# Pre-implementation native test candidate (not run). Mock provider only; synthetic
# account 000000000000 and the example.com documentation domain.
mock_provider "aws" {}

variables {
  expected_scope = { environment = "dev", partition = "aws", region = "ca-central-1", account_id = "000000000000" }
  name_prefix    = "test-dev"
  zone           = { domain = "dev.example.com", create = true }
  cloudfront_aliases = {
    viewer = { name = "app.dev.example.com", distribution_domain = "d111111abcdef8.cloudfront.net", ipv6_enabled = true }
  }
  acm_validation_records = [
    { name = "_x1.app.dev.example.com.", type = "CNAME", value = "_y1.acm-validations.aws." },
    { name = "_x1.app.dev.example.com.", type = "CNAME", value = "_y1.acm-validations.aws." },
  ]
}

run "alias_validation_and_caa" {
  command = plan

  assert {
    condition     = length(aws_route53_record.cloudfront) == 2 && aws_route53_record.cloudfront["viewer-aaaa"].type == "AAAA"
    error_message = "Each viewer name gets A and AAAA alias records."
  }
  assert {
    condition     = one(aws_route53_record.cloudfront["viewer-a"].alias).zone_id == "Z2FDTNDATAQYW2"
    error_message = "Aliases target the fixed CloudFront hosted zone."
  }
  assert {
    condition     = length(aws_route53_record.acm_validation) == 1
    error_message = "Duplicate validation names (SANs) produce one record."
  }
  assert {
    condition     = length(aws_route53_record.caa) == 1 && length(aws_route53_query_log.this) == 0
    error_message = "CAA is on by default; query logging is off without a log group."
  }
}

run "rejects_alias_outside_zone" {
  command = plan
  variables {
    cloudfront_aliases = { viewer = { name = "app.example.org", distribution_domain = "d111111abcdef8.cloudfront.net" } }
  }
  expect_failures = [var.cloudfront_aliases]
}

run "rejects_zone_both_modes" {
  command = plan
  variables {
    zone = { domain = "dev.example.com", create = true, zone_id = "Z0000000000000000000" }
  }
  expect_failures = [var.zone]
}

run "rejects_dnssec_for_existing_zone" {
  command = plan
  variables {
    zone   = { domain = "dev.example.com", zone_id = "Z0000000000000000000" }
    dnssec = { kms_key_arn = "arn:aws:kms:us-east-1:000000000000:key/00000000-0000-0000-0000-000000000001" }
  }
  expect_failures = [var.dnssec]
}
