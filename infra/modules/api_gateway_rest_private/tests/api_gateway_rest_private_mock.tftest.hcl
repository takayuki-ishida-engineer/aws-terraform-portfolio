# Pre-implementation native test candidate (pass 10, not run). Mock provider only;
# synthetic account 000000000000, no real API, certificate or network.
mock_provider "aws" {}

variables {
  expected_scope = { environment = "dev", partition = "aws", region = "ca-central-1", account_id = "000000000000" }
  name_prefix    = "test-dev"
  rest_core = {
    rest_api_id            = "a1b2c3d4e5"
    root_resource_id       = "r00t000000"
    authorizer_id          = "auth00"
    approved_custom_scopes = ["portfolio-api/read", "portfolio-api/write", "portfolio-api/admin"]
  }
  vpc_link = {
    subnets = {
      private1 = { id = "subnet-00000000000000001", az_id = "cac1-az1" }
      private2 = { id = "subnet-00000000000000002", az_id = "cac1-az2" }
    }
    security_group_ids = ["sg-00000000000000001"]
    supported_az_ids   = ["cac1-az1", "cac1-az2"]
  }
  backend = {
    nlb_arn                = "arn:aws:elasticloadbalancing:ca-central-1:000000000000:loadbalancer/net/test-dev-nlb/0123456789abcdef"
    hostname               = "api-backend.example.com"
    client_certificate_arn = "arn:aws:acm:ca-central-1:000000000000:certificate/00000000-0000-0000-0000-000000000001"
  }
  routes = {
    items-read  = { path = "items/{proxy+}", methods = ["GET", "HEAD"], scope = "portfolio-api/read" }
    items-write = { path = "items/{proxy+}", methods = ["POST", "PUT", "PATCH", "DELETE"], scope = "portfolio-api/write" }
    admin       = { path = "admin/{proxy+}", methods = ["GET", "POST", "PUT", "PATCH", "DELETE"], scope = "portfolio-api/admin" }
  }
  stage = {
    name                   = "dev"
    throttling_rate_limit  = 50
    throttling_burst_limit = 100
    log_retention_days     = 30
    log_kms_key_arn        = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000002"
  }
}

run "private_v2_strict_tls" {
  command = plan

  assert {
    condition = alltrue([for i in aws_api_gateway_integration.this : i.type == "HTTP_PROXY" && i.connection_type == "VPC_LINK" &&
      i.integration_target == var.backend.nlb_arn && startswith(i.uri, "https://api-backend.example.com/") &&
    !one(i.tls_config).insecure_skip_verification])
    error_message = "Every integration is an HTTPS proxy over VPC Link V2 with verification on."
  }
  assert {
    condition     = length(aws_api_gateway_method.this) == 11 && alltrue([for m in aws_api_gateway_method.this : m.authorization == "COGNITO_USER_POOLS" && length(m.authorization_scopes) == 1])
    error_message = "Every method uses the Cognito authorizer with exactly one tier scope."
  }
  assert {
    condition     = aws_api_gateway_method.this["admin-delete"].authorization_scopes == toset(["portfolio-api/admin"]) && aws_api_gateway_method.this["items-read-get"].authorization_scopes == toset(["portfolio-api/read"])
    error_message = "Admin and read tiers stay separated."
  }
  assert {
    condition     = length(aws_api_gateway_authorizer.origin) == 0 && output.prod_origin_authorization == null && output.api_reference_payload.authorizer_id == var.rest_core.authorizer_id && length(keys(output.api_reference_payload)) == 3
    error_message = "Keep the fixture on the original C4 contract."
  }
  assert {
    condition     = aws_api_gateway_stage.this.client_certificate_id == var.backend.client_certificate_arn && one(aws_api_gateway_method_settings.all.settings).data_trace_enabled == false
    error_message = "Stage presents the ACM client certificate and never logs bodies."
  }
}

run "unsupported_az_refused" {
  command = plan
  variables {
    vpc_link = {
      subnets = {
        private1 = { id = "subnet-00000000000000001", az_id = "cac1-az1" }
        private3 = { id = "subnet-00000000000000003", az_id = "cac1-az4" }
      }
      security_group_ids = ["sg-00000000000000001"]
      supported_az_ids   = ["cac1-az1", "cac1-az2"]
    }
  }
  expect_failures = [var.vpc_link]
}

run "pca_arn_refused" {
  command = plan
  variables {
    backend = {
      nlb_arn                = "arn:aws:elasticloadbalancing:ca-central-1:000000000000:loadbalancer/net/test-dev-nlb/0123456789abcdef"
      hostname               = "api-backend.example.com"
      client_certificate_arn = "arn:aws:acm-pca:ca-central-1:000000000000:certificate-authority/00000000-0000-0000-0000-000000000001/certificate/0123"
    }
  }
  expect_failures = [var.backend]
}

run "unapproved_scope_refused" {
  command = plan
  variables {
    routes = { items = { path = "items", methods = ["GET"], scope = "portfolio-api/superuser" } }
  }
  expect_failures = [aws_apigatewayv2_vpc_link.this]
}
