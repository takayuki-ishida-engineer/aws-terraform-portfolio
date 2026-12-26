# Plans the shared sign-in module with threat protection. All identifiers are dummies.
mock_provider "aws" {}

variables {
  expected_scope             = { environment = "prod", partition = "aws", region = "ca-central-1", account_id = "000000000000" }
  name_prefix                = "project-prod"
  feature_plan               = "PLUS"
  threat_protection          = true
  allow_dev_loopback         = false
  callback_urls              = ["https://client.example.invalid/callback"]
  logout_urls                = ["https://client.example.invalid/logout"]
  default_redirect_uri       = "https://client.example.invalid/callback"
  resource_server_identifier = "portfolio-api"
  scopes                     = { read = "Read approved records" }
  approved_scope_names       = ["read"]
  mfa_configuration          = "ON"
  password_minimum_length    = 14
  access_token_minutes       = 15
  id_token_minutes           = 15
  refresh_token_hours        = 8
}

run "leaked_passwords_are_blocked" {
  command = plan
  module {
    source = "../../../../modules/cognito_auth"
  }
  assert {
    condition     = one(aws_cognito_user_pool.this.user_pool_add_ons).advanced_security_mode == "ENFORCED" && one(one(aws_cognito_risk_configuration.this[0].compromised_credentials_risk_configuration).actions).event_action == "BLOCK"
    error_message = "The PLUS plan must enforce threat protection and block leaked passwords."
  }
}

run "essentials_plan_has_no_threat_protection" {
  command = plan
  module {
    source = "../../../../modules/cognito_auth"
  }
  variables {
    feature_plan      = "ESSENTIALS"
    threat_protection = false
  }
  assert {
    condition     = length(aws_cognito_user_pool.this.user_pool_add_ons) == 0 && length(aws_cognito_risk_configuration.this) == 0
    error_message = "Without the PLUS plan nothing of it may be configured."
  }
}

run "threat_protection_needs_the_plan" {
  command = plan
  module {
    source = "../../../../modules/cognito_auth"
  }
  variables {
    feature_plan = "ESSENTIALS"
  }
  expect_failures = [var.threat_protection]
}
