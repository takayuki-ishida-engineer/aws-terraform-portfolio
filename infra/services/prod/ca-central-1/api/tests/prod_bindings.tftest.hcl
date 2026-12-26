# Offline synthetic only. Not proof of an issuer or an operational signature.
mock_provider "aws" {}
override_resource {
  override_during = plan
  target          = module.api_gateway_rest.aws_api_gateway_rest_api.this
  values          = { id = "resttest123" }
}
override_resource {
  override_during = plan
  target          = module.api_gateway_rest.aws_api_gateway_authorizer.this
  values          = { id = "authtest123" }
}
override_resource {
  override_during = plan
  target          = module.cognito_auth.aws_cognito_user_pool.this
  values          = { "id" : "ca-central-1_TestPool", "arn" : "arn:aws:cognito-idp:ca-central-1:000000000000:userpool/ca-central-1_TestPool", "endpoint" : "cognito-idp.ca-central-1.amazonaws.com/ca-central-1_TestPool" }
}
override_resource {
  override_during = plan
  target          = module.cognito_auth.aws_cognito_user_pool_client.this
  values          = { "id" : "testclient123" }
}
override_resource {
  override_during = plan
  target          = module.cognito_auth.aws_cognito_managed_login_branding.this
  values          = { "managed_login_branding_id" : "test-branding" }
}
variables {
  aws_account_id             = "000000000000"
  project                    = "fixture"
  feature_plan               = "ESSENTIALS"
  callback_urls              = ["https://client.example.invalid/callback"]
  logout_urls                = ["https://client.example.invalid/logout"]
  default_redirect_uri       = "https://client.example.invalid/callback"
  resource_server_identifier = "portfolio-api"
  scopes                     = { "read" : "Read approved records", "write" : "Write approved records" }
  approved_scope_names       = ["read"]
  mfa_configuration          = "ON"
  password_minimum_length    = 14
  access_token_minutes       = 15
  id_token_minutes           = 15
  refresh_token_hours        = 8
  scope                      = { "project" = "fixture", "partition" = "aws", "environment" = "prod", "region" = "ca-central-1", "account_id" = "000000000000" }
}
run "input_required" {
  command = plan
  assert {
    condition     = output.private_integration_receipt_check.status == "INPUT_REQUIRED" && !output.private_integration_receipt_check.activation_permitted
    error_message = "Absent metadata must not become ready."
  }
}
run "synthetic_matching_projection_still_blocked" {
  command = plan
  variables {
    private_candidate = { "network_vpc" = "vpc-00000001", "ingress_vpc" = "vpc-00000001", "private_subnets" = { "a" = "subnet-00000001", "b" = "subnet-00000002" }, "ingress_subnets" = { "a" = "subnet-00000001", "b" = "subnet-00000002" }, "az_by_key" = { "a" = "cac1-az1", "b" = "cac1-az2" }, "nlb_arn" = "arn:aws:elasticloadbalancing:ca-central-1:000000000000:loadbalancer/net/test/0000000000000000", "link_sg" = "sg-00000001", "target_group_arn" = "arn:aws:elasticloadbalancing:ca-central-1:000000000000:targetgroup/test/0000000000000000", "controller_target_group_arn" = "arn:aws:elasticloadbalancing:ca-central-1:000000000000:targetgroup/test/0000000000000000", "server_name" = "gateway.example.invalid", "backend_port" = 8443, "server_acm" = "arn:aws:acm:ca-central-1:000000000000:certificate/00000000-0000-0000-0000-000000000003", "backend_client_acm" = "arn:aws:acm:ca-central-1:000000000000:certificate/00000000-0000-0000-0000-000000000004", "truststore_bucket" = "fixture-prod-trust", "truststore_key" = "truststore.pem", "truststore_version" = "synthetic-v1", "regional_acl" = "arn:aws:wafv2:ca-central-1:000000000000:regional/webacl/test/00000000-0000-0000-0000-000000000009" }
    binding_witness   = { "scope" = { "project" = "fixture", "partition" = "aws", "environment" = "prod", "region" = "ca-central-1", "account_id" = "000000000000" }, "generation" = "synthetic-generation-1", "producer" = "synthetic-producer", "reviewer" = "synthetic-reviewer", "receipt_id" = "synthetic-receipt", "evaluated_at" = "2000-01-01T00:00:01Z", "valid_from" = "2000-01-01T00:00:00Z", "valid_until" = "2000-01-02T00:00:00Z", "input_sha256" = "79ec9dd57471b84b3f174098445c474127c36e6811b1e5e2a5bdfeaee1355625" }
  }
  assert {
    condition     = output.private_integration_receipt_check.status == "BLOCKED" && !output.private_integration_receipt_check.activation_permitted
    error_message = "Even a matching offline projection cannot authorize activation."
  }
}
run "different_generation_digest" {
  command = plan
  variables {
    private_candidate = { "network_vpc" = "vpc-00000001", "ingress_vpc" = "vpc-00000001", "private_subnets" = { "a" = "subnet-00000001", "b" = "subnet-00000002" }, "ingress_subnets" = { "a" = "subnet-00000001", "b" = "subnet-00000002" }, "az_by_key" = { "a" = "cac1-az1", "b" = "cac1-az2" }, "nlb_arn" = "arn:aws:elasticloadbalancing:ca-central-1:000000000000:loadbalancer/net/test/0000000000000000", "link_sg" = "sg-00000001", "target_group_arn" = "arn:aws:elasticloadbalancing:ca-central-1:000000000000:targetgroup/test/0000000000000000", "controller_target_group_arn" = "arn:aws:elasticloadbalancing:ca-central-1:000000000000:targetgroup/test/0000000000000000", "server_name" = "gateway.example.invalid", "backend_port" = 8443, "server_acm" = "arn:aws:acm:ca-central-1:000000000000:certificate/00000000-0000-0000-0000-000000000003", "backend_client_acm" = "arn:aws:acm:ca-central-1:000000000000:certificate/00000000-0000-0000-0000-000000000004", "truststore_bucket" = "fixture-prod-trust", "truststore_key" = "truststore.pem", "truststore_version" = "synthetic-v1", "regional_acl" = "arn:aws:wafv2:ca-central-1:000000000000:regional/webacl/test/00000000-0000-0000-0000-000000000009" }
    binding_witness   = { "scope" = { "project" = "fixture", "partition" = "aws", "environment" = "prod", "region" = "ca-central-1", "account_id" = "000000000000" }, "generation" = "synthetic-generation-1", "producer" = "synthetic-producer", "reviewer" = "synthetic-reviewer", "receipt_id" = "synthetic-receipt", "evaluated_at" = "2000-01-01T00:00:01Z", "valid_from" = "2000-01-01T00:00:00Z", "valid_until" = "2000-01-02T00:00:00Z", "input_sha256" = "0000000000000000000000000000000000000000000000000000000000000000" }
  }
  expect_failures = [output.private_integration_receipt_check]
}
run "expiry_boundary_is_exclusive" {
  command = plan
  variables {
    private_candidate = { "network_vpc" = "vpc-00000001", "ingress_vpc" = "vpc-00000001", "private_subnets" = { "a" = "subnet-00000001", "b" = "subnet-00000002" }, "ingress_subnets" = { "a" = "subnet-00000001", "b" = "subnet-00000002" }, "az_by_key" = { "a" = "cac1-az1", "b" = "cac1-az2" }, "nlb_arn" = "arn:aws:elasticloadbalancing:ca-central-1:000000000000:loadbalancer/net/test/0000000000000000", "link_sg" = "sg-00000001", "target_group_arn" = "arn:aws:elasticloadbalancing:ca-central-1:000000000000:targetgroup/test/0000000000000000", "controller_target_group_arn" = "arn:aws:elasticloadbalancing:ca-central-1:000000000000:targetgroup/test/0000000000000000", "server_name" = "gateway.example.invalid", "backend_port" = 8443, "server_acm" = "arn:aws:acm:ca-central-1:000000000000:certificate/00000000-0000-0000-0000-000000000003", "backend_client_acm" = "arn:aws:acm:ca-central-1:000000000000:certificate/00000000-0000-0000-0000-000000000004", "truststore_bucket" = "fixture-prod-trust", "truststore_key" = "truststore.pem", "truststore_version" = "synthetic-v1", "regional_acl" = "arn:aws:wafv2:ca-central-1:000000000000:regional/webacl/test/00000000-0000-0000-0000-000000000009" }
    binding_witness   = { "scope" = { "project" = "fixture", "partition" = "aws", "environment" = "prod", "region" = "ca-central-1", "account_id" = "000000000000" }, "generation" = "synthetic-generation-1", "producer" = "synthetic-producer", "reviewer" = "synthetic-reviewer", "receipt_id" = "synthetic-receipt", "evaluated_at" = "2000-01-02T00:00:00Z", "valid_from" = "2000-01-01T00:00:00Z", "valid_until" = "2000-01-02T00:00:00Z", "input_sha256" = "79ec9dd57471b84b3f174098445c474127c36e6811b1e5e2a5bdfeaee1355625" }
  }
  expect_failures = [var.binding_witness]
}
