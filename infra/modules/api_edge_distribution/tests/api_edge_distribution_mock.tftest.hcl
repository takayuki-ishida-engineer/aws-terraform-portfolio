# Offline plan of the distribution with synthetic values and a mock provider.
mock_provider "aws" {}

variables {
  scope          = { project = "project", environment = "prod", partition = "aws", account_id = "000000000000", region = "ca-central-1" }
  viewer         = { domain = "app.example.invalid", certificate_arn = "arn:aws:acm:us-east-1:000000000000:certificate/00000000-0000-0000-0000-000000000001" }
  origin         = { domain = "origin.example.invalid", client_certificate_arn = "arn:aws:acm:us-east-1:000000000000:certificate/00000000-0000-0000-0000-000000000002" }
  web_acl_arn    = "arn:aws:wafv2:us-east-1:000000000000:global/webacl/project-prod-waf-viewer/00000000-0000-0000-0000-000000000003"
  log_bucket_arn = "arn:aws:s3:::project-prod-s3-network-logs"
}

run "origin_reached_only_with_the_client_certificate" {
  command = plan
  assert {
    condition     = one(aws_cloudfront_distribution.this.origin).custom_origin_config[0].origin_mtls_config[0].client_certificate_arn == var.origin.client_certificate_arn && one(aws_cloudfront_distribution.this.origin).custom_origin_config[0].origin_protocol_policy == "https-only"
    error_message = "The origin must see the client certificate over HTTPS."
  }
  assert {
    condition     = aws_cloudfront_distribution.this.web_acl_id == var.web_acl_arn && !aws_cloudfront_distribution.this.enabled && aws_cloudfront_distribution.this.viewer_certificate[0].minimum_protocol_version == "TLSv1.2_2021"
    error_message = "The distribution needs the viewer web ACL and stays disabled by default."
  }
  assert {
    condition     = !contains(aws_cloudwatch_log_delivery.this.record_fields, "cs(Cookie)") && !contains(aws_cloudwatch_log_delivery.this.record_fields, "cs-uri-query") && aws_cloudwatch_log_delivery.this.region == "us-east-1"
    error_message = "Access logs must not record cookies or query strings."
  }
}

run "execute_api_origin_is_refused" {
  command = plan
  variables {
    origin = { domain = "a1b2c3d4e5.execute-api.ca-central-1.amazonaws.com", client_certificate_arn = "arn:aws:acm:us-east-1:000000000000:certificate/00000000-0000-0000-0000-000000000002" }
  }
  expect_failures = [var.origin]
}

run "shared_certificate_is_refused" {
  command = plan
  variables {
    origin = { domain = "origin.example.invalid", client_certificate_arn = "arn:aws:acm:us-east-1:000000000000:certificate/00000000-0000-0000-0000-000000000001" }
  }
  expect_failures = [var.origin]
}

run "missing_viewer_acl_is_refused" {
  command = plan
  variables {
    web_acl_arn = "arn:aws:wafv2:ca-central-1:000000000000:regional/webacl/project-prod-waf-api/00000000-0000-0000-0000-000000000003"
  }
  expect_failures = [var.web_acl_arn]
}
