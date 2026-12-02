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
      origin_request_policy_id = "00000000-0000-0000-0000-000000000002"
      cache_policy_id          = "00000000-0000-0000-0000-000000000003"
    }
  }
  assert {
    condition = (
      length(aws_cloudfront_distribution.this) == 1 &&
      !aws_cloudfront_distribution.this["candidate"].enabled &&
      one(aws_cloudfront_distribution.this["candidate"].origin).domain_name == "origin.fixture.invalid" &&
      one(one(aws_cloudfront_distribution.this["candidate"].origin).custom_origin_config).origin_protocol_policy == "https-only" &&
      one(one(aws_cloudfront_distribution.this["candidate"].origin).custom_origin_config).origin_ssl_protocols == toset(["TLSv1.2"]) &&
      aws_cloudfront_distribution.this["candidate"].viewer_certificate[0].minimum_protocol_version == "TLSv1.2_2021" &&
      aws_cloudfront_distribution.this["candidate"].default_cache_behavior[0].viewer_protocol_policy == "https-only"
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
      origin_request_policy_id = "00000000-0000-0000-0000-000000000002"
      cache_policy_id          = "00000000-0000-0000-0000-000000000003"
    }
  }
  expect_failures = [var.configuration]
}
