# gate preimpl-rest-private-integration.tf var.rest_private_integration == null
# gate origin-authorization.tf var.prod_origin_authorization == null
# Offline plan behind the gate: CloudFront origin domain, WAF, VPC link and the private load balancer. All identifiers are dummies.
mock_provider "aws" {}
override_resource {
  override_during = plan
  target          = module.api_gateway_rest.aws_api_gateway_rest_api.this
  values          = { id = "a1b2c3d4e5" }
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

override_resource {
  override_during = plan
  target          = aws_lambda_function.origin_admission["prod"]
  values          = { qualified_arn = "arn:aws:lambda:ca-central-1:000000000000:function:fixture-prod-lambda-origin-admission:5" }
}

override_resource {
  override_during = plan
  target          = aws_cloudwatch_log_group.origin_admission["prod"]
  values          = { arn = "arn:aws:logs:ca-central-1:000000000000:log-group:/aws/lambda/fixture-prod-lambda-origin-admission" }
}

variables {
  prod_origin_authorization = {
    api                  = "a1b2c3d4e5"
    target               = "origin.example.invalid"
    generation           = 9
    table_arn            = "arn:aws:dynamodb:ca-central-1:000000000000:table/fixture-prod-ddb-origin-state"
    key_fingerprints     = { A = "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa", B = "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb" }
    issuer               = "https://cognito-idp.ca-central-1.amazonaws.com/ca-central-1_TestPool"
    client_id            = "testclient123"
    identifier           = "portfolio-api"
    config_sha256        = "cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc"
    bundle_bucket        = "fixture-prod-artifacts"
    bundle_key           = "origin-admission/dddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddd.zip"
    bundle_version       = "synthetic-version"
    bundle_sha256_base64 = "3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d0="
    boundary_arn         = "arn:aws:iam::000000000000:policy/fixture-admission"
    approval_sha256      = "eeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeee"
    edge = {
      scope         = { project = "fixture", partition = "aws", environment = "prod", region = "ca-central-1", account_id = "000000000000" }
      state_key     = "fixture/prod/ca-central-1/edge/terraform.tfstate"
      state_version = "synthetic-version"
      module        = "module.waf_protection[\"api\"]"
      arn           = "arn:aws:wafv2:ca-central-1:000000000000:regional/webacl/fixture-prod-waf-api/00000000-0000-0000-0000-000000000009"
      id            = "00000000-0000-0000-0000-000000000009"
      generation    = 1
      guard_sha256  = "ffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff"
      blocked       = true
    }
    create_domain = false
  }
  aws_account_id             = "000000000000"
  project                    = "fixture"
  feature_plan               = "ESSENTIALS"
  callback_urls              = ["https://client.example.invalid/callback"]
  logout_urls                = ["https://client.example.invalid/logout"]
  default_redirect_uri       = "https://client.example.invalid/callback"
  resource_server_identifier = "portfolio-api"
  scopes                     = { "read" : "Read approved records", "write" : "Write approved records", "admin" : "Administer records" }
  approved_scope_names       = ["admin", "read", "write"]
  mfa_configuration          = "ON"
  password_minimum_length    = 14
  access_token_minutes       = 15
  id_token_minutes           = 15
  refresh_token_hours        = 8
  scope                      = { "project" = "fixture", "partition" = "aws", "environment" = "prod", "region" = "ca-central-1", "account_id" = "000000000000" }
  private_candidate          = { "network_vpc" = "vpc-00000001", "ingress_vpc" = "vpc-00000001", "private_subnets" = { "a" = "subnet-00000001", "b" = "subnet-00000002" }, "ingress_subnets" = { "a" = "subnet-00000001", "b" = "subnet-00000002" }, "az_by_key" = { "a" = "cac1-az1", "b" = "cac1-az2" }, "nlb_arn" = "arn:aws:elasticloadbalancing:ca-central-1:000000000000:loadbalancer/net/test/0000000000000000", "link_sg" = "sg-00000001", "target_group_arn" = "arn:aws:elasticloadbalancing:ca-central-1:000000000000:targetgroup/test/0000000000000000", "controller_target_group_arn" = "arn:aws:elasticloadbalancing:ca-central-1:000000000000:targetgroup/test/0000000000000000", "server_name" = "gateway.example.invalid", "backend_port" = 8443, "server_acm" = "arn:aws:acm:ca-central-1:000000000000:certificate/00000000-0000-0000-0000-000000000003", "backend_client_acm" = "arn:aws:acm:ca-central-1:000000000000:certificate/00000000-0000-0000-0000-000000000004", "truststore_bucket" = "fixture-prod-trust", "truststore_key" = "truststore.pem", "truststore_version" = "synthetic-v1", "regional_acl" = "arn:aws:wafv2:ca-central-1:000000000000:regional/webacl/fixture-prod-waf-api/00000000-0000-0000-0000-000000000009" }
  binding_witness            = { "scope" = { "project" = "fixture", "partition" = "aws", "environment" = "prod", "region" = "ca-central-1", "account_id" = "000000000000" }, "generation" = "synthetic-generation-1", "producer" = "synthetic-producer", "reviewer" = "synthetic-reviewer", "receipt_id" = "synthetic-receipt", "evaluated_at" = "2000-01-01T00:00:01Z", "valid_from" = "2000-01-01T00:00:00Z", "valid_until" = "2000-01-02T00:00:00Z", "input_sha256" = "f86f5c3cbc919830b5fa549706c3c70a4dc243571c222bb870003ee501fd8681" }
  certificate_ref = {
    status            = "READY"
    section           = "backend-client"
    certificate_arn   = "arn:aws:acm:ca-central-1:000000000000:certificate/00000000-0000-0000-0000-000000000004"
    parameter_name    = "/fixture/prod/ca-central-1/pki/backend-client-certificate-arn"
    parameter_version = 2
    receipt_sha256    = "1111111111111111111111111111111111111111111111111111111111111111"
    not_after         = "2027-03-01T00:00:00Z"
  }
  rest_private_integration = {
    network_ref = {
      interface_version  = 2
      scope              = { project = "fixture", environment = "prod", partition = "aws", account_id = "000000000000", region = "ca-central-1" }
      vpc_id             = "vpc-00000001"
      private_subnet_ids = { a = "subnet-00000001", b = "subnet-00000002" }
      public_subnet_ids  = { a = "subnet-00000003", b = "subnet-00000004" }
      subnet_az_ids      = { private = { a = "cac1-az1", b = "cac1-az2" } }
    }
    private_ingress_ref = {
      interface_version                 = 1
      scope                             = { environment = "prod", partition = "aws", account_id = "000000000000", region = "ca-central-1" }
      vpc_id                            = "vpc-00000001"
      nlb_arn                           = "arn:aws:elasticloadbalancing:ca-central-1:000000000000:loadbalancer/net/test/0000000000000000"
      vpc_link_client_security_group_id = "sg-00000001"
      private_subnet_ids                = { a = "subnet-00000001", b = "subnet-00000002" }
      backend_target_port               = 8443
    }
    vpc_link_subnet_keys = ["a", "b"]
    key_ref = {
      keys = {
        "logs"        = { key_arn = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000001", alias_name = "alias/fixture-prod-kms-logs" }
        "data"        = { key_arn = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000002", alias_name = "alias/fixture-prod-kms-data" }
        "ops"         = { key_arn = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000003", alias_name = "alias/fixture-prod-kms-ops" }
        "security"    = { key_arn = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000004", alias_name = "alias/fixture-prod-kms-security" }
        "backup"      = { key_arn = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000005", alias_name = "alias/fixture-prod-kms-backup" }
        "eks-secrets" = { key_arn = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000006", alias_name = "alias/fixture-prod-kms-eks-secrets" }
      }
    }
    waf_ref = {
      scope                = { project = "fixture", environment = "prod", partition = "aws", account_id = "000000000000", region = "ca-central-1" }
      regional_waf_acl_arn = "arn:aws:wafv2:ca-central-1:000000000000:regional/webacl/fixture-prod-waf-api/00000000-0000-0000-0000-000000000009"
    }
    backend_hostname       = "gateway.example.invalid"
    client_certificate_arn = "arn:aws:acm:ca-central-1:000000000000:certificate/00000000-0000-0000-0000-000000000004"
    origin_domain = {
      domain_name        = "origin.example.invalid"
      certificate_arn    = "arn:aws:acm:ca-central-1:000000000000:certificate/00000000-0000-0000-0000-000000000003"
      truststore_version = "synthetic-v1"
      storage_ref = {
        scope   = { project = "fixture", environment = "prod", partition = "aws", account_id = "000000000000", region = "ca-central-1" }
        buckets = { "mtls-truststore" = { bucket_name = "fixture-prod-trust", bucket_arn = "arn:aws:s3:::fixture-prod-trust" } }
      }
    }
  }
}

run "every_route_has_its_scope_and_the_private_path" {
  command = plan
  assert {
    condition     = length(output.rest_private_integration) == 1 && output.rest_private_integration["this"].stage.name == "prod" && output.rest_private_integration["this"].backend_requirements.server_name == "gateway.example.invalid"
    error_message = "The stage reaches the private gateway by its own name."
  }
  assert {
    condition = alltrue([for route in values(output.rest_private_integration["this"].route_contract) :
      endswith(route.scope, startswith(route.path, "/admin/") ? "/admin" : contains(["GET", "HEAD"], route.method) ? "/read" : "/write")
    ]) && length(output.rest_private_integration["this"].route_contract) == 11
    error_message = "Reading, writing and administration need different scopes, and no route is open."
  }
  assert {
    condition     = output.prod_origin_authorization.ttl == 0 && output.prod_origin_authorization.association == var.private_candidate.regional_acl && output.rest_private_integration["this"].origin_domain == null
    error_message = "CERT-28 protects the stage before a domain can exist."
  }
  assert {
    condition     = output.api_reference_candidate.status == "BLOCKED" && !output.private_integration_receipt_check.activation_permitted
    error_message = "A complete plan is still no permission to activate."
  }
}

run "the_admission_reader_uses_the_table_key_only_through_dynamodb" {
  command = plan
  assert {
    condition = jsonencode([for s in jsondecode(aws_iam_role_policy.origin_admission["prod"].policy).Statement : s if anytrue([for action in flatten([s.Action]) : startswith(action, "kms:")])]) == jsonencode([{
      Effect    = "Allow"
      Action    = "kms:Decrypt"
      Resource  = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000003"
      Condition = { StringEquals = { "kms:ViaService" = "dynamodb.ca-central-1.amazonaws.com" } }
    }])
    error_message = "The reader decrypts with the operations key through DynamoDB and has no other key right."
  }
}

run "another_certificate_than_the_ready_one_is_refused" {
  command = plan
  variables {
    certificate_ref = {
      status            = "READY"
      section           = "backend-client"
      certificate_arn   = "arn:aws:acm:ca-central-1:000000000000:certificate/00000000-0000-0000-0000-000000000005"
      parameter_name    = "/fixture/prod/ca-central-1/pki/backend-client-certificate-arn"
      parameter_version = 2
      receipt_sha256    = "1111111111111111111111111111111111111111111111111111111111111111"
      not_after         = "2027-03-01T00:00:00Z"
    }
  }
  expect_failures = [var.rest_private_integration]
}

run "zones_that_differ_from_the_network_are_refused" {
  command = plan
  variables {
    private_candidate = { "network_vpc" = "vpc-00000001", "ingress_vpc" = "vpc-00000001", "private_subnets" = { "a" = "subnet-00000001", "b" = "subnet-00000002" }, "ingress_subnets" = { "a" = "subnet-00000001", "b" = "subnet-00000002" }, "az_by_key" = { "a" = "cac1-az2", "b" = "cac1-az1" }, "nlb_arn" = "arn:aws:elasticloadbalancing:ca-central-1:000000000000:loadbalancer/net/test/0000000000000000", "link_sg" = "sg-00000001", "target_group_arn" = "arn:aws:elasticloadbalancing:ca-central-1:000000000000:targetgroup/test/0000000000000000", "controller_target_group_arn" = "arn:aws:elasticloadbalancing:ca-central-1:000000000000:targetgroup/test/0000000000000000", "server_name" = "gateway.example.invalid", "backend_port" = 8443, "server_acm" = "arn:aws:acm:ca-central-1:000000000000:certificate/00000000-0000-0000-0000-000000000003", "backend_client_acm" = "arn:aws:acm:ca-central-1:000000000000:certificate/00000000-0000-0000-0000-000000000004", "truststore_bucket" = "fixture-prod-trust", "truststore_key" = "truststore.pem", "truststore_version" = "synthetic-v1", "regional_acl" = "arn:aws:wafv2:ca-central-1:000000000000:regional/webacl/fixture-prod-waf-api/00000000-0000-0000-0000-000000000009" }
  }
  expect_failures = [var.rest_private_integration, output.private_integration_receipt_check]
}

run "two_matching_foreign_acl_inputs_still_fail" {
  command = plan
  variables {
    private_candidate = { "network_vpc" = "vpc-00000001", "ingress_vpc" = "vpc-00000001", "private_subnets" = { "a" = "subnet-00000001", "b" = "subnet-00000002" }, "ingress_subnets" = { "a" = "subnet-00000001", "b" = "subnet-00000002" }, "az_by_key" = { "a" = "cac1-az1", "b" = "cac1-az2" }, "nlb_arn" = "arn:aws:elasticloadbalancing:ca-central-1:000000000000:loadbalancer/net/test/0000000000000000", "link_sg" = "sg-00000001", "target_group_arn" = "arn:aws:elasticloadbalancing:ca-central-1:000000000000:targetgroup/test/0000000000000000", "controller_target_group_arn" = "arn:aws:elasticloadbalancing:ca-central-1:000000000000:targetgroup/test/0000000000000000", "server_name" = "gateway.example.invalid", "backend_port" = 8443, "server_acm" = "arn:aws:acm:ca-central-1:000000000000:certificate/00000000-0000-0000-0000-000000000003", "backend_client_acm" = "arn:aws:acm:ca-central-1:000000000000:certificate/00000000-0000-0000-0000-000000000004", "truststore_bucket" = "fixture-prod-trust", "truststore_key" = "truststore.pem", "truststore_version" = "synthetic-v1", "regional_acl" = "arn:aws:wafv2:ca-central-1:000000000000:regional/webacl/fixture-prod-waf-api/00000000-0000-0000-0000-000000000008" }
    binding_witness   = { "scope" = { "project" = "fixture", "partition" = "aws", "environment" = "prod", "region" = "ca-central-1", "account_id" = "000000000000" }, "generation" = "synthetic-generation-1", "producer" = "synthetic-producer", "reviewer" = "synthetic-reviewer", "receipt_id" = "synthetic-receipt", "evaluated_at" = "2000-01-01T00:00:01Z", "valid_from" = "2000-01-01T00:00:00Z", "valid_until" = "2000-01-02T00:00:00Z", "input_sha256" = "4a308c415683016a9c429c7032158378f9cc08aed1809dc30ab68adeecd1ebfc" }
    rest_private_integration = {
      network_ref = {
        interface_version  = 2
        scope              = { project = "fixture", environment = "prod", partition = "aws", account_id = "000000000000", region = "ca-central-1" }
        vpc_id             = "vpc-00000001"
        private_subnet_ids = { a = "subnet-00000001", b = "subnet-00000002" }
        public_subnet_ids  = { a = "subnet-00000003", b = "subnet-00000004" }
        subnet_az_ids      = { private = { a = "cac1-az1", b = "cac1-az2" } }
      }
      private_ingress_ref = {
        interface_version                 = 1
        scope                             = { environment = "prod", partition = "aws", account_id = "000000000000", region = "ca-central-1" }
        vpc_id                            = "vpc-00000001"
        nlb_arn                           = "arn:aws:elasticloadbalancing:ca-central-1:000000000000:loadbalancer/net/test/0000000000000000"
        vpc_link_client_security_group_id = "sg-00000001"
        private_subnet_ids                = { a = "subnet-00000001", b = "subnet-00000002" }
        backend_target_port               = 8443
      }
      vpc_link_subnet_keys = ["a", "b"]
      key_ref = {
        keys = {
          "logs"        = { key_arn = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000001", alias_name = "alias/fixture-prod-kms-logs" }
          "data"        = { key_arn = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000002", alias_name = "alias/fixture-prod-kms-data" }
          "ops"         = { key_arn = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000003", alias_name = "alias/fixture-prod-kms-ops" }
          "security"    = { key_arn = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000004", alias_name = "alias/fixture-prod-kms-security" }
          "backup"      = { key_arn = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000005", alias_name = "alias/fixture-prod-kms-backup" }
          "eks-secrets" = { key_arn = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000006", alias_name = "alias/fixture-prod-kms-eks-secrets" }
        }
      }
      waf_ref = {
        scope                = { project = "fixture", environment = "prod", partition = "aws", account_id = "000000000000", region = "ca-central-1" }
        regional_waf_acl_arn = "arn:aws:wafv2:ca-central-1:000000000000:regional/webacl/fixture-prod-waf-api/00000000-0000-0000-0000-000000000008"
      }
      backend_hostname       = "gateway.example.invalid"
      client_certificate_arn = "arn:aws:acm:ca-central-1:000000000000:certificate/00000000-0000-0000-0000-000000000004"
      origin_domain = {
        domain_name        = "origin.example.invalid"
        certificate_arn    = "arn:aws:acm:ca-central-1:000000000000:certificate/00000000-0000-0000-0000-000000000003"
        truststore_version = "synthetic-v1"
        storage_ref = {
          scope   = { project = "fixture", environment = "prod", partition = "aws", account_id = "000000000000", region = "ca-central-1" }
          buckets = { "mtls-truststore" = { bucket_name = "fixture-prod-trust", bucket_arn = "arn:aws:s3:::fixture-prod-trust" } }
        }
      }
    }
  }
  expect_failures = [var.prod_origin_authorization]
}
