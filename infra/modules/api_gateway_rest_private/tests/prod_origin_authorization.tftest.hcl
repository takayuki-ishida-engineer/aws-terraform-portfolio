mock_provider "aws" {}

variables {
  expected_scope = { environment = "prod", partition = "aws", region = "ca-central-1", account_id = "000000000000" }
  name_prefix    = "test-prod"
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
    nlb_arn                = "arn:aws:elasticloadbalancing:ca-central-1:000000000000:loadbalancer/net/test-prod-nlb/0123456789abcdef"
    hostname               = "api-backend.example.com"
    client_certificate_arn = "arn:aws:acm:ca-central-1:000000000000:certificate/00000000-0000-0000-0000-000000000001"
  }
  routes = {
    api-read  = { path = "api/{proxy+}", methods = ["GET", "HEAD"], scope = "portfolio-api/read" }
    api-write = { path = "api/{proxy+}", methods = ["POST", "PUT", "PATCH", "DELETE"], scope = "portfolio-api/write" }
    admin     = { path = "admin/{proxy+}", methods = ["GET", "POST", "PUT", "PATCH", "DELETE"], scope = "portfolio-api/admin" }
  }
  stage = {
    name                   = "prod"
    throttling_rate_limit  = 50
    throttling_burst_limit = 100
    log_retention_days     = 30
    log_kms_key_arn        = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000002"
  }
  regional_waf_acl_arn = "arn:aws:wafv2:ca-central-1:000000000000:regional/webacl/test-prod-waf-api/00000000-0000-0000-0000-000000000008"
  origin_domain = {
    domain_name        = "origin.example.invalid"
    certificate_arn    = "arn:aws:acm:ca-central-1:000000000000:certificate/00000000-0000-0000-0000-000000000003"
    truststore_uri     = "s3://test-prod-trust/truststore.pem"
    truststore_version = "synthetic-v1"
  }
  prod_origin_authorization = {
    target           = "origin.example.invalid"
    generation       = 9
    function_arn     = "arn:aws:lambda:ca-central-1:000000000000:function:test-prod-lambda-origin-admission:5"
    config_sha256    = "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
    key_fingerprints = { A = "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb", B = "cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc" }
    identifier       = "portfolio-api"
    acl_arn          = "arn:aws:wafv2:ca-central-1:000000000000:regional/webacl/test-prod-waf-api/00000000-0000-0000-0000-000000000008"
    acl_generation   = 1
    acl_blocked      = true
    create_domain    = false
  }
}

run "prod_custom_only_no_domain_during_stage_bootstrap" {
  command = plan
  assert {
    condition     = length(aws_api_gateway_method.this) == 11 && alltrue([for m in aws_api_gateway_method.this : m.authorization == "CUSTOM" && try(length(m.authorization_scopes), 0) == 0])
    error_message = "PROD must use only the dedicated authorizer."
  }
  assert {
    condition     = aws_api_gateway_authorizer.origin["prod"].type == "REQUEST" && output.prod_origin_authorization.ttl == 0 && aws_lambda_permission.origin["prod"].qualifier == "5" && aws_lambda_permission.origin["prod"].source_account == var.expected_scope.account_id
    error_message = "REQUEST authorization cannot be cached or granted to an alias."
  }
  assert {
    condition     = length(aws_wafv2_web_acl_association.stage) == 1 && output.prod_origin_authorization.association == var.regional_waf_acl_arn && output.origin_domain == null && length(aws_api_gateway_base_path_mapping.origin) == 0
    error_message = "Only the protected stage may be created before readback."
  }
  assert {
    condition     = length(output.prod_origin_authorization.scopes) == 11 && output.prod_origin_authorization.scopes["admin-delete"] == "portfolio-api/admin" && output.prod_origin_authorization.scopes["api-read-get"] == "portfolio-api/read" && output.prod_origin_authorization.scopes["api-write-put"] == "portfolio-api/write"
    error_message = "The versioned function needs the approved tier for each method."
  }
  assert {
    condition     = toset(values(output.prod_origin_authorization.context)) == toset(["context.authorizer.subject", "context.authorizer.client_id", "context.authorizer.scope"]) && output.api_reference_payload.authorizer_id == var.rest_core.authorizer_id
    error_message = "Keep flat identity and legacy Core reference contracts separate."
  }
}

run "domain_after_block_and_stage_receipt" {
  command = plan
  variables {
    prod_origin_authorization = {
      target           = "origin.example.invalid"
      generation       = 9
      function_arn     = "arn:aws:lambda:ca-central-1:000000000000:function:test-prod-lambda-origin-admission:5"
      config_sha256    = "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
      key_fingerprints = { A = "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb", B = "cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc" }
      identifier       = "portfolio-api"
      acl_arn          = "arn:aws:wafv2:ca-central-1:000000000000:regional/webacl/test-prod-waf-api/00000000-0000-0000-0000-000000000008"
      acl_generation   = 1
      acl_blocked      = true
      create_domain    = true
      stage_association = {
        arn             = "arn:aws:wafv2:ca-central-1:000000000000:regional/webacl/test-prod-waf-api/00000000-0000-0000-0000-000000000008"
        stage_arn       = "arn:aws:apigateway:ca-central-1::/restapis/a1b2c3d4e5/stages/prod"
        generation      = 1
        blocking_proven = true
        receipt_sha256  = "4444444444444444444444444444444444444444444444444444444444444444"
      }
    }
  }
  assert {
    condition     = length(aws_api_gateway_domain_name.origin) == 1 && length(aws_api_gateway_base_path_mapping.origin) == 1 && one(aws_wafv2_web_acl_association.stage[*].web_acl_arn) == var.regional_waf_acl_arn && var.prod_origin_authorization.acl_blocked
    error_message = "The same ACL must protect the stage when the origin is attached under the emergency block."
  }
}

run "no_stage_receipt" {
  command = plan
  variables {
    prod_origin_authorization = {
      target           = "origin.example.invalid"
      generation       = 9
      function_arn     = "arn:aws:lambda:ca-central-1:000000000000:function:test-prod-lambda-origin-admission:5"
      config_sha256    = "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
      key_fingerprints = { A = "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb", B = "cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc" }
      identifier       = "portfolio-api"
      acl_arn          = "arn:aws:wafv2:ca-central-1:000000000000:regional/webacl/test-prod-waf-api/00000000-0000-0000-0000-000000000008"
      acl_generation   = 1
      acl_blocked      = true
      create_domain    = true
    }
  }
  expect_failures = [var.prod_origin_authorization]
}

run "other_stage" {
  command = plan
  variables {
    prod_origin_authorization = {
      target           = "origin.example.invalid"
      generation       = 9
      function_arn     = "arn:aws:lambda:ca-central-1:000000000000:function:test-prod-lambda-origin-admission:5"
      config_sha256    = "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
      key_fingerprints = { A = "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb", B = "cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc" }
      identifier       = "portfolio-api"
      acl_arn          = "arn:aws:wafv2:ca-central-1:000000000000:regional/webacl/test-prod-waf-api/00000000-0000-0000-0000-000000000008"
      acl_generation   = 1
      acl_blocked      = true
      create_domain    = true
      stage_association = {
        arn             = "arn:aws:wafv2:ca-central-1:000000000000:regional/webacl/test-prod-waf-api/00000000-0000-0000-0000-000000000008"
        stage_arn       = "arn:aws:apigateway:ca-central-1::/restapis/a1b2c3d4e5/stages/stg"
        generation      = 1
        blocking_proven = true
        receipt_sha256  = "4444444444444444444444444444444444444444444444444444444444444444"
      }
    }
  }
  expect_failures = [var.prod_origin_authorization]
}

run "origin_without_initial_block" {
  command = plan
  variables {
    prod_origin_authorization = {
      target           = "origin.example.invalid"
      generation       = 9
      function_arn     = "arn:aws:lambda:ca-central-1:000000000000:function:test-prod-lambda-origin-admission:5"
      config_sha256    = "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
      key_fingerprints = { A = "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb", B = "cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc" }
      identifier       = "portfolio-api"
      acl_arn          = "arn:aws:wafv2:ca-central-1:000000000000:regional/webacl/test-prod-waf-api/00000000-0000-0000-0000-000000000008"
      acl_generation   = 1
      acl_blocked      = true
      create_domain    = true
      stage_association = {
        arn             = "arn:aws:wafv2:ca-central-1:000000000000:regional/webacl/test-prod-waf-api/00000000-0000-0000-0000-000000000008"
        stage_arn       = "arn:aws:apigateway:ca-central-1::/restapis/a1b2c3d4e5/stages/prod"
        generation      = 1
        blocking_proven = false
        receipt_sha256  = "4444444444444444444444444444444444444444444444444444444444444444"
      }
    }
  }
  expect_failures = [var.prod_origin_authorization]
}

run "alias_instead_of_version" {
  command = plan
  variables {
    prod_origin_authorization = {
      target           = "origin.example.invalid"
      generation       = 9
      function_arn     = "arn:aws:lambda:ca-central-1:000000000000:function:test-prod-lambda-origin-admission:alias"
      config_sha256    = "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
      key_fingerprints = { A = "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb", B = "cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc" }
      identifier       = "portfolio-api"
      acl_arn          = "arn:aws:wafv2:ca-central-1:000000000000:regional/webacl/test-prod-waf-api/00000000-0000-0000-0000-000000000008"
      acl_generation   = 1
      acl_blocked      = true
      create_domain    = false
    }
  }
  expect_failures = [var.prod_origin_authorization]
}

run "foreign_acl" {
  command = plan
  variables {
    prod_origin_authorization = {
      target           = "origin.example.invalid"
      generation       = 9
      function_arn     = "arn:aws:lambda:ca-central-1:000000000000:function:test-prod-lambda-origin-admission:5"
      config_sha256    = "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
      key_fingerprints = { A = "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb", B = "cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc" }
      identifier       = "portfolio-api"
      acl_arn          = "arn:aws:wafv2:ca-central-1:000000000000:regional/webacl/test-prod-waf-api/00000000-0000-0000-0000-000000000009"
      acl_generation   = 1
      acl_blocked      = true
      create_domain    = false
    }
  }
  expect_failures = [var.prod_origin_authorization]
}

run "api_replan_during_a_later_emergency" {
  command = plan
  variables {
    prod_origin_authorization = {
      target           = "origin.example.invalid"
      generation       = 9
      function_arn     = "arn:aws:lambda:ca-central-1:000000000000:function:test-prod-lambda-origin-admission:5"
      config_sha256    = "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
      key_fingerprints = { A = "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb", B = "cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc" }
      identifier       = "portfolio-api"
      acl_arn          = "arn:aws:wafv2:ca-central-1:000000000000:regional/webacl/test-prod-waf-api/00000000-0000-0000-0000-000000000008"
      acl_generation   = 4
      acl_blocked      = true
      create_domain    = true
      stage_association = {
        arn             = "arn:aws:wafv2:ca-central-1:000000000000:regional/webacl/test-prod-waf-api/00000000-0000-0000-0000-000000000008"
        stage_arn       = "arn:aws:apigateway:ca-central-1::/restapis/a1b2c3d4e5/stages/prod"
        generation      = 4
        blocking_proven = true
        domain_on_stage = "origin.example.invalid"
        receipt_sha256  = "4444444444444444444444444444444444444444444444444444444444444444"
      }
    }
  }
  assert {
    condition     = length(aws_api_gateway_domain_name.origin) == 1 && length(aws_api_gateway_base_path_mapping.origin) == 1 && one(aws_wafv2_web_acl_association.stage[*].web_acl_arn) == var.regional_waf_acl_arn && var.prod_origin_authorization.acl_blocked
    error_message = "The same ACL must protect the stage when the origin is attached under the emergency block."
  }
}
