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
