# Offline plan of the three entrances with synthetic values and a mock provider.
mock_provider "aws" {}

variables {
  scope         = { project = "project", environment = "prod", partition = "aws", account_id = "000000000000", region = "ca-central-1" }
  purpose       = "api"
  resource_arns = []
  api_guard     = { generation = 1, observed_generation = 0, blocked = true }
  logs          = { kms_key_arn = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000000" }
}

run "api_entrance" {
  command = plan
  variables {
    api_security = true
    bot_control  = { inspection_level = "COMMON" }
  }
  assert {
    condition     = output.rule_order == ["emergency-stop", "AWSManagedRulesAmazonIpReputationList", "AWSManagedRulesAnonymousIpList", "rate-all", "AWSManagedRulesKnownBadInputsRuleSet", "AWSManagedRulesCommonRuleSet", "AWSManagedRulesSQLiRuleSet", "AWSManagedRulesBotControlRuleSet", "AWSManagedRulesAPISecurityRuleSet"]
    error_message = "Hostile sources and rate limits must be judged before contents and paid inspections."
  }
  assert {
    condition     = aws_wafv2_web_acl.this.scope == "REGIONAL" && length(aws_wafv2_web_acl_association.this) == 0 && output.log_group_name == "aws-waf-logs-project-prod-waf-api"
    error_message = "Only api State may associate the REST stage. Logging keeps the mandatory prefix."
  }
  assert {
    condition = length([for r in aws_wafv2_web_acl.this.rule : r if try(
      r.name == "emergency-stop" && r.priority == 0 && length(one(r.action).block) == 1 &&
      one(one(r.statement).size_constraint_statement).comparison_operator == "GE" &&
      one(one(r.statement).size_constraint_statement).size == 0 &&
      length(one(one(one(r.statement).size_constraint_statement).field_to_match).uri_path) == 1 &&
      one(one(one(r.statement).size_constraint_statement).text_transformation).type == "NONE", false
    )]) == 1
    error_message = "The first rule must block every URI, even the empty path."
  }
  assert {
    condition     = length(aws_wafv2_web_acl_logging_configuration.this.redacted_fields) == 3
    error_message = "Authorization, cookie and query string must be redacted."
  }
}

run "viewer_entrance" {
  command = plan
  variables {
    api_guard     = null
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
    api_guard       = null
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
    api_guard     = null
    purpose       = "login"
    resource_arns = ["arn:aws:cognito-idp:ca-central-1:000000000000:userpool/ca-central-1_EXAMPLE12"]
  }
  expect_failures = [var.sensitive_paths]
}

run "login_challenge_is_refused" {
  command = plan
  variables {
    api_guard       = null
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

run "rest_stage_must_not_be_owned_by_edge" {
  command = plan
  variables {
    resource_arns = ["arn:aws:apigateway:ca-central-1::/restapis/a1b2c3d4e5/stages/prod"]
  }
  expect_failures = [var.resource_arns]
}

run "missing_api_guard_stops" {
  command = plan
  variables {
    api_guard = null
  }
  expect_failures = [var.api_guard]
}

run "stale_block_generation_stops" {
  command = plan
  variables {
    api_guard = { generation = 2, observed_generation = 3, blocked = true }
  }
  expect_failures = [var.api_guard]
}

run "same_generation_cannot_release" {
  command = plan
  variables {
    api_guard = { generation = 3, observed_generation = 3, blocked = false, release_sha256 = "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa" }
  }
  expect_failures = [var.api_guard]
}

run "new_generation_without_receipt_cannot_release" {
  command = plan
  variables {
    api_guard = { generation = 4, observed_generation = 3, blocked = false }
  }
  expect_failures = [var.api_guard]
}
