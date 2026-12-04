mock_provider "aws" {}

variables {
  scope = {
    project     = "fixture"
    environment = "dev"
    partition   = "aws"
    region      = "ca-central-1"
    account_id  = "000000000000"
  }
}

run "synthetic_contract" {
  command = plan
  variables {
    configuration = { name = "fixture-dev-rest-link", rest_api_id = "a1b2c3d4", route_resource_id = "resource1", authorizer_id = "authorizer", method = "GET", authorization_scopes = ["app/read"], nlb_arn = "arn:aws:elasticloadbalancing:ca-central-1:000000000000:loadbalancer/net/fixture/0000000000000000", tls_hostname = "backend.example.invalid", subnet_ids = ["subnet-00000000", "subnet-00000001"], security_group_ids = ["sg-00000000"] }
  }
  assert {
    condition = (
      length(aws_apigatewayv2_vpc_link.rest) == 1 && aws_api_gateway_method.private["candidate"].authorization == "COGNITO_USER_POOLS" &&
      aws_api_gateway_integration.private["candidate"].connection_type == "VPC_LINK" &&
      aws_api_gateway_integration.private["candidate"].uri == "https://backend.example.invalid:443" &&
      !aws_api_gateway_integration.private["candidate"].tls_config[0].insecure_skip_verification
    )
    error_message = "Require REST V2 private proxy, Cognito and strict TLS without activating a Stage."
  }
}

run "non_synthetic_scope_refused" {
  command = plan
  variables {
    scope = {
      project     = "fixture"
      environment = "dev"
      partition   = "aws"
      region      = "ca-central-1"
      account_id  = "111111111111"
    }
    configuration = { name = "fixture-dev-rest-link", rest_api_id = "a1b2c3d4", route_resource_id = "resource1", authorizer_id = "authorizer", method = "GET", authorization_scopes = ["app/read"], nlb_arn = "arn:aws:elasticloadbalancing:ca-central-1:000000000000:loadbalancer/net/fixture/0000000000000000", tls_hostname = "backend.example.invalid", subnet_ids = ["subnet-00000000", "subnet-00000001"], security_group_ids = ["sg-00000000"] }
  }
  expect_failures = [var.configuration]
}

run "regional_origin_mtls_fixed" {
  command = plan
  variables {
    configuration = { name = "fixture-dev-rest-link", rest_api_id = "a1b2c3d4", route_resource_id = "resource1", authorizer_id = "authorizer", method = "GET", authorization_scopes = ["app/read"], nlb_arn = "arn:aws:elasticloadbalancing:ca-central-1:000000000000:loadbalancer/net/fixture/0000000000000000", tls_hostname = "backend.example.invalid", subnet_ids = ["subnet-00000000", "subnet-00000001"], security_group_ids = ["sg-00000000"], rest_origin = { hostname = "origin.fixture.invalid", server_certificate_arn = "arn:aws:acm:ca-central-1:000000000000:certificate/33333333-3333-3333-3333-333333333333", truststore_uri = "s3://fixture-dev-origin-truststore/trust/ca.pem", truststore_version = "fixture-version-1", stage = "dev" } }
  }
  assert {
    condition = (
      toset(one(aws_api_gateway_domain_name.origin["candidate"].endpoint_configuration).types) == toset(["REGIONAL"]) &&
      aws_api_gateway_domain_name.origin["candidate"].security_policy == "TLS_1_2" &&
      one(aws_api_gateway_domain_name.origin["candidate"].mutual_tls_authentication).truststore_version == "fixture-version-1" &&
      aws_api_gateway_base_path_mapping.origin["candidate"].api_id == "a1b2c3d4" &&
      aws_api_gateway_base_path_mapping.origin["candidate"].stage_name == "dev"
    )
    error_message = "Require the exact Regional mTLS origin and REST stage mapping."
  }
}

run "foreign_truststore_refused" {
  command = plan
  variables {
    configuration = { name = "fixture-dev-rest-link", rest_api_id = "a1b2c3d4", route_resource_id = "resource1", authorizer_id = "authorizer", method = "GET", authorization_scopes = ["app/read"], nlb_arn = "arn:aws:elasticloadbalancing:ca-central-1:000000000000:loadbalancer/net/fixture/0000000000000000", tls_hostname = "backend.example.invalid", subnet_ids = ["subnet-00000000", "subnet-00000001"], security_group_ids = ["sg-00000000"], rest_origin = { hostname = "origin.fixture.invalid", server_certificate_arn = "arn:aws:acm:ca-central-1:000000000000:certificate/33333333-3333-3333-3333-333333333333", truststore_uri = "s3://fixture-dev-origin-truststore/trust/ca.pem", truststore_version = "unpinned-version", stage = "dev" } }
  }
  expect_failures = [aws_api_gateway_domain_name.origin]
}
