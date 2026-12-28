# gate entrance-protection.tf var.api_emergency == null
# gate preimpl-route53-dns.tf var.route53_dns == null
# gate entrance-protection.tf var.entrance_protection == null
# Offline plan behind the gates: the public name points to the protected distribution. The repository keeps every gate closed. All identifiers are dummies.
mock_provider "aws" {}

override_resource {
  target          = module.api_edge_distribution["this"].aws_cloudfront_distribution.this
  override_during = plan
  values          = { id = "E00000000000001", arn = "arn:aws:cloudfront::111111111111:distribution/E00000000000001", domain_name = "d00000000000001.cloudfront.net", hosted_zone_id = "Z2FDTNDATAQYW2" }
}

override_resource {
  target          = module.waf_protection["api"].aws_wafv2_web_acl.this
  override_during = plan
  values          = { arn = "arn:aws:wafv2:ca-central-1:111111111111:regional/webacl/project-prod-waf-api/00000000-0000-0000-0000-000000000009" }
}

variables {
  api_emergency = {
    guard        = { generation = 2, observed_generation = 1, blocked = false, release_sha256 = "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa" }
    guard_sha256 = "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb"
    logs_key_arn = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000001"
  }
  scope = { project = "project", environment = "prod", partition = "aws", account_id = "111111111111", region = "ca-central-1" }
  origin_certificate_ref = {
    status            = "READY"
    section           = "origin-client"
    certificate_arn   = "arn:aws:acm:us-east-1:111111111111:certificate/00000000-0000-0000-0000-000000000002"
    parameter_name    = "/project/prod/ca-central-1/pki/origin-client-certificate-arn"
    parameter_version = 2
    receipt_sha256    = "0000000000000000000000000000000000000000000000000000000000000000"
    not_after         = "2027-04-01T00:00:00Z"
  }
  entrance_protection = {
    viewer         = { domain = "app.example.invalid", certificate_arn = "arn:aws:acm:us-east-1:111111111111:certificate/00000000-0000-0000-0000-000000000001" }
    origin         = { domain = "origin.example.invalid", client_certificate_arn = "arn:aws:acm:us-east-1:111111111111:certificate/00000000-0000-0000-0000-000000000002" }
    api            = { stage_arn = "arn:aws:apigateway:ca-central-1::/restapis/a1b2c3d4e5/stages/prod", acl_arn = "arn:aws:wafv2:ca-central-1:111111111111:regional/webacl/project-prod-waf-api/00000000-0000-0000-0000-000000000009", released_generation = 2, origin_domain = "origin.example.invalid", certificate_version = 2, association_sha256 = "cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc", release_sha256 = "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa" }
    login          = { user_pool_arns = ["arn:aws:cognito-idp:ca-central-1:111111111111:userpool/ca-central-1_EXAMPLE12"], sensitive_paths = { sign-in = { path_prefix = "/login", limit = 20 } } }
    logs_key_arn   = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000001"
    log_bucket_arn = "arn:aws:s3:::project-prod-s3-network-logs"
  }
  route53_dns = {
    zone               = { domain = "example.invalid", create = true }
    viewer_names       = ["app.example.invalid"]
    dnssec_kms_key_arn = "arn:aws:kms:us-east-1:111111111111:key/00000000-0000-0000-0000-000000000009"
  }
}

run "the_name_points_to_the_protected_distribution" {
  command = plan
  assert {
    condition     = output.preimpl_route53_dns["public"].alias_fqdns["app-example-invalid"] == "app.example.invalid" && local.viewer_distribution.distribution_domain_name == "d00000000000001.cloudfront.net"
    error_message = "The alias uses the distribution behind the web ACL."
  }
}

run "a_name_that_the_distribution_does_not_serve_is_refused" {
  command = plan
  variables {
    route53_dns = {
      zone               = { domain = "example.invalid", create = true }
      viewer_names       = ["other.example.invalid"]
      dnssec_kms_key_arn = "arn:aws:kms:us-east-1:111111111111:key/00000000-0000-0000-0000-000000000009"
    }
  }
  expect_failures = [output.preimpl_route53_dns]
}

run "public_name_refuses_a_different_release_record" {
  command = plan
  variables {
    api_emergency = {
      guard        = { generation = 2, observed_generation = 1, blocked = false, release_sha256 = "dddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddd" }
      guard_sha256 = "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb"
      logs_key_arn = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000001"
    }
  }
  expect_failures = [var.entrance_protection]
}
