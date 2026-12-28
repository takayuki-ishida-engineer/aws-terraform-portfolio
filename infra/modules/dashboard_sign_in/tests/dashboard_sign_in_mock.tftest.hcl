# Offline plan of the operator sign-in with synthetic values and a mock provider.
mock_provider "aws" {}

variables {
  scope         = { project = "project", environment = "prod", partition = "aws", account_id = "000000000000", region = "ca-central-1" }
  grafana_host  = "grafana.internal.example.invalid"
  domain_prefix = "project-prod-operators"
}

run "invited_people_with_a_second_factor" {
  command = plan
  assert {
    condition     = one(aws_cognito_user_pool.operators.admin_create_user_config).allow_admin_create_user_only && aws_cognito_user_pool.operators.mfa_configuration == "ON" && aws_cognito_user_pool.operators.deletion_protection == "ACTIVE"
    error_message = "Nobody signs up alone, and everybody needs an authenticator app."
  }
  assert {
    condition     = !aws_cognito_user_pool_client.grafana.generate_secret && join(",", aws_cognito_user_pool_client.grafana.allowed_oauth_flows) == "code" && join(",", aws_cognito_user_pool_client.grafana.callback_urls) == "https://grafana.internal.example.invalid/login/generic_oauth"
    error_message = "The client has no secret and one address."
  }
  assert {
    condition     = output.sign_in.domain == "project-prod-operators.auth.ca-central-1.amazoncognito.com" && join(",", output.sign_in.groups) == "grafana-admins,grafana-editors,grafana-viewers"
    error_message = "The firewall list and the Grafana values need these names."
  }
}

run "the_keys_of_the_same_pool_check_the_token" {
  command = plan
  override_resource {
    target          = aws_cognito_user_pool.operators
    override_during = plan
    values          = { id = "ca-central-1_TestPool", endpoint = "cognito-idp.ca-central-1.amazonaws.com/ca-central-1_TestPool" }
  }
  assert {
    condition     = output.sign_in.keys_url == "https://cognito-idp.ca-central-1.amazonaws.com/ca-central-1_TestPool/.well-known/jwks.json"
    error_message = "Grafana accepts only a token that this user pool has signed."
  }
}

run "address_with_a_path_is_refused" {
  command = plan
  variables {
    grafana_host = "https://grafana.example.invalid/x"
  }
  expect_failures = [var.grafana_host]
}

run "reserved_word_is_refused" {
  command = plan
  variables {
    domain_prefix = "project-aws-operators"
  }
  expect_failures = [var.domain_prefix]
}
