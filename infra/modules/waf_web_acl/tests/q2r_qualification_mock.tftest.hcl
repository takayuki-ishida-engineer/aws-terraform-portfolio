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
    configuration = { name = "fixture-dev-regional-waf", regional_rest_stage_arn = "arn:aws:apigateway:ca-central-1::/restapis/example/stages/dev" }
  }
  expect_failures = [var.configuration]
}
