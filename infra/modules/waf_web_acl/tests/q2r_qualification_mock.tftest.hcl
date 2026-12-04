mock_provider "aws" {}

variables {
  scope = { project = "fixture", environment = "dev", partition = "aws", account_id = "000000000000", region = "ca-central-1" }
}

run "fixed_positive" {
  command = plan
  variables {
    configuration = { name = "fixture-dev-regional-waf", regional_rest_stage_arn = "" }
  }
  assert {
    condition     = length(aws_wafv2_web_acl_association.this) == 0 && aws_wafv2_web_acl.this["candidate"].scope == "REGIONAL" && !aws_wafv2_web_acl.this["candidate"].visibility_config[0].sampled_requests_enabled
    error_message = "The scoped configuration must produce only its approved synthetic plan boundary."
  }
}

run "unqualified_binding_refused" {
  command = plan
  variables {
    configuration = { name = "fixture-dev-regional-waf", regional_rest_stage_arn = "arn:aws:apigateway:ca-central-1::/apis/a1b2c3d4/stages/dev" }
  }
  expect_failures = [var.configuration]
}

run "regional_stage_association_fixed" {
  command = plan
  variables {
    configuration = { name = "fixture-dev-regional-waf", regional_rest_stage_arn = "arn:aws:apigateway:ca-central-1::/restapis/a1b2c3d4/stages/dev", viewer_host = "viewer.fixture.invalid" }
  }
  assert {
    condition = (
      aws_wafv2_web_acl.viewer["candidate"].scope == "CLOUDFRONT" &&
      aws_wafv2_web_acl.viewer["candidate"].region == "us-east-1" &&
      one([for rule in aws_wafv2_web_acl.viewer["candidate"].rule : rule if rule.name == "deny-other-viewer-host"]).priority == 0 &&
      one([for rule in aws_wafv2_web_acl.viewer["candidate"].rule : rule if rule.name == "deny-other-viewer-host"]).statement[0].not_statement[0].statement[0].byte_match_statement[0].search_string == "viewer.fixture.invalid"
    )
    error_message = "CloudFront scope must block a Host other than its approved viewer hostname before other rules."
  }
  assert {
    condition     = aws_wafv2_web_acl.this["candidate"].scope == "REGIONAL" && aws_wafv2_web_acl_association.this["candidate"].resource_arn == "arn:aws:apigateway:ca-central-1::/restapis/a1b2c3d4/stages/dev"
    error_message = "Only the exact Regional REST API stage is associated."
  }
}
