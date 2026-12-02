mock_provider "aws" {}

variables {
  scope = { project = "fixture", environment = "dev", partition = "aws", region = "ca-central-1", account_id = "000000000000" }
}

run "synthetic_https_distribution" {
  command = plan
  variables {
    configuration = {
      viewer_domain            = "viewer.fixture.invalid"
      origin_domain            = "origin.fixture.invalid"
      viewer_certificate_arn   = "arn:aws:acm:us-east-1:000000000000:certificate/00000000-0000-0000-0000-000000000001"
      origin_request_policy_id = "b689b0a8-53d0-40ab-baf2-68738e2966ac"
      cache_policy_id          = "4135ea2d-6df8-44a3-9df3-4b5a84be39ad"
      origin_client_cert_arn   = "arn:aws:acm:us-east-1:000000000000:certificate/11111111-1111-1111-1111-111111111111"
      web_acl_arn              = "arn:aws:wafv2:us-east-1:000000000000:global/webacl/fixture-dev-global-waf/22222222-2222-2222-2222-222222222222"
    }
  }
  assert {
    condition = (
      length(aws_cloudfront_distribution.this) == 1 &&
      !aws_cloudfront_distribution.this["candidate"].enabled &&
      one(aws_cloudfront_distribution.this["candidate"].origin).domain_name == "origin.fixture.invalid" &&
      one(one(aws_cloudfront_distribution.this["candidate"].origin).custom_origin_config).origin_protocol_policy == "https-only" &&
      one(one(aws_cloudfront_distribution.this["candidate"].origin).custom_origin_config).origin_mtls_config[0].client_certificate_arn == "arn:aws:acm:us-east-1:000000000000:certificate/11111111-1111-1111-1111-111111111111" &&
      aws_cloudfront_distribution.this["candidate"].web_acl_id == "arn:aws:wafv2:us-east-1:000000000000:global/webacl/fixture-dev-global-waf/22222222-2222-2222-2222-222222222222" &&
      one(one(aws_cloudfront_distribution.this["candidate"].origin).custom_origin_config).origin_ssl_protocols == toset(["TLSv1.2"]) &&
      aws_cloudfront_distribution.this["candidate"].viewer_certificate[0].minimum_protocol_version == "TLSv1.2_2021" &&
      aws_cloudfront_distribution.this["candidate"].default_cache_behavior[0].viewer_protocol_policy == "https-only" &&
      aws_cloudfront_distribution.this["candidate"].default_cache_behavior[0].cache_policy_id == "4135ea2d-6df8-44a3-9df3-4b5a84be39ad" &&
      aws_cloudfront_distribution.this["candidate"].default_cache_behavior[0].origin_request_policy_id == "b689b0a8-53d0-40ab-baf2-68738e2966ac" &&
      toset([for error in aws_cloudfront_distribution.this["candidate"].custom_error_response : error.error_code]) == toset([400, 403, 404, 405, 414, 416, 500, 501, 502, 503, 504]) &&
      alltrue([for error in aws_cloudfront_distribution.this["candidate"].custom_error_response : error.error_caching_min_ttl == 0])
    )
    error_message = "The synthetic distribution must remain disabled and enforce HTTPS at both boundaries."
  }
}

run "reject_wrong_viewer_certificate_region" {
  command = plan
  variables {
    configuration = {
      viewer_domain            = "viewer.fixture.invalid"
      origin_domain            = "origin.fixture.invalid"
      viewer_certificate_arn   = "arn:aws:acm:ca-central-1:000000000000:certificate/00000000-0000-0000-0000-000000000001"
      origin_request_policy_id = "b689b0a8-53d0-40ab-baf2-68738e2966ac"
      cache_policy_id          = "4135ea2d-6df8-44a3-9df3-4b5a84be39ad"
      origin_client_cert_arn   = "arn:aws:acm:us-east-1:000000000000:certificate/11111111-1111-1111-1111-111111111111"
      web_acl_arn              = "arn:aws:wafv2:us-east-1:000000000000:global/webacl/fixture-dev-global-waf/22222222-2222-2222-2222-222222222222"
    }
  }
  expect_failures = [var.configuration]
}

run "reject_unqualified_cache_policy" {
  command = plan
  variables {
    configuration = {
      viewer_domain            = "viewer.fixture.invalid"
      origin_domain            = "origin.fixture.invalid"
      viewer_certificate_arn   = "arn:aws:acm:us-east-1:000000000000:certificate/00000000-0000-0000-0000-000000000001"
      origin_request_policy_id = "b689b0a8-53d0-40ab-baf2-68738e2966ac"
      cache_policy_id          = "00000000-0000-0000-0000-000000000003"
      origin_client_cert_arn   = "arn:aws:acm:us-east-1:000000000000:certificate/11111111-1111-1111-1111-111111111111"
      web_acl_arn              = "arn:aws:wafv2:us-east-1:000000000000:global/webacl/fixture-dev-global-waf/22222222-2222-2222-2222-222222222222"
    }
  }
  expect_failures = [var.configuration]
}
