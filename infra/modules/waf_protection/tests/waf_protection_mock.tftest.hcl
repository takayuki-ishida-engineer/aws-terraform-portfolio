# Offline plan of the three entrances with synthetic values and a mock provider.
mock_provider "aws" {}

variables {
  scope         = { project = "project", environment = "prod", partition = "aws", account_id = "000000000000", region = "ca-central-1" }
  purpose       = "api"
  resource_arns = ["arn:aws:apigateway:ca-central-1::/restapis/a1b2c3d4e5/stages/v1"]
  logs          = { kms_key_arn = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000000" }
}

run "api_entrance" {
  command = plan
  variables {
    api_security = true
    bot_control  = { inspection_level = "COMMON" }
  }
  assert {
    condition     = output.rule_order == ["AWSManagedRulesAmazonIpReputationList", "AWSManagedRulesAnonymousIpList", "rate-all", "AWSManagedRulesKnownBadInputsRuleSet", "AWSManagedRulesCommonRuleSet", "AWSManagedRulesSQLiRuleSet", "AWSManagedRulesBotControlRuleSet", "AWSManagedRulesAPISecurityRuleSet"]
    error_message = "Hostile sources and rate limits must be judged before contents and paid inspections."
  }
  assert {
    condition     = aws_wafv2_web_acl.this.scope == "REGIONAL" && length(aws_wafv2_web_acl_association.this) == 1 && output.log_group_name == "aws-waf-logs-project-prod-waf-api"
    error_message = "The REST stage must be associated and logged under the mandatory prefix."
  }
  assert {
    condition     = length(aws_wafv2_web_acl_logging_configuration.this.redacted_fields) == 3
    error_message = "Authorization, cookie and query string must be redacted."
  }
}

run "viewer_entrance" {
  command = plan
  variables {
    purpose       = "viewer"
    resource_arns = []
    viewer_host   = "app.example.invalid"
    logs          = {}
  }
  assert {
    condition     = aws_wafv2_web_acl.this.scope == "CLOUDFRONT" && aws_wafv2_web_acl.this.region == "us-east-1" && output.rule_order[0] == "deny-other-host" && length(aws_wafv2_web_acl_association.this) == 0
    error_message = "The viewer ACL belongs to us-east-1, rejects other hosts and is attached through the distribution."
  }
}

run "login_entrance" {
  command = plan
  variables {
    purpose         = "login"
    resource_arns   = ["arn:aws:cognito-idp:ca-central-1:000000000000:userpool/ca-central-1_EXAMPLE12"]
    sensitive_paths = { sign-in = { path_prefix = "/login", limit = 20 }, token = { path_prefix = "/oauth2/token", limit = 60 } }
  }
  assert {
    condition     = contains(output.rule_order, "rate-sign-in") && contains(output.rule_order, "rate-token") && !contains(output.rule_order, "AWSManagedRulesAPISecurityRuleSet")
    error_message = "The sign-in paths need their own limits."
  }
}

run "login_without_limits_is_refused" {
  command = plan
  variables {
    purpose       = "login"
    resource_arns = ["arn:aws:cognito-idp:ca-central-1:000000000000:userpool/ca-central-1_EXAMPLE12"]
  }
  expect_failures = [var.sensitive_paths]
}

run "login_challenge_is_refused" {
  command = plan
  variables {
    purpose         = "login"
    resource_arns   = ["arn:aws:cognito-idp:ca-central-1:000000000000:userpool/ca-central-1_EXAMPLE12"]
    sensitive_paths = { sign-in = { path_prefix = "/login", limit = 20 } }
    bot_control     = { inspection_level = "TARGETED" }
  }
  expect_failures = [var.bot_control]
}

run "http_api_is_refused" {
  command = plan
  variables {
    resource_arns = ["arn:aws:apigateway:ca-central-1::/apis/a1b2c3d4e5/stages/v1"]
  }
  expect_failures = [var.resource_arns]
}

run "source_lists_cannot_be_weakened" {
  command = plan
  variables {
    count_only = ["AWSManagedRulesAmazonIpReputationList"]
  }
  expect_failures = [var.count_only]
}

run "key_of_another_region_is_refused" {
  command = plan
  variables {
    logs = { kms_key_arn = "arn:aws:kms:us-east-1:000000000000:key/00000000-0000-0000-0000-000000000000" }
  }
  expect_failures = [var.logs]
}
