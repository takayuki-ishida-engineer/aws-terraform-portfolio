# Pre-implementation native test: the database network and access candidates stay
# inert under the M2a rule (mock provider, synthetic account 000000000000).
mock_provider "aws" {}

variables {
  scope = {
    project     = "project"
    environment = "dev"
    partition   = "aws"
    account_id  = "000000000000"
    region      = "ca-central-1"
  }
}

run "database_candidates_inert_by_default" {
  command = plan
  assert {
    condition     = length(output.database_tier_candidate) == 0 && length(output.dynamodb_gateway_endpoint_candidate) == 0 && length(output.database_access_candidate) == 0
    error_message = "No database network or access candidate may be created while its input is null."
  }
}

run "database_tier_refused" {
  command = plan
  variables {
    database_tier = {
      vpc_id   = "vpc-0123456789abcdef0"
      vpc_cidr = "10.20.0.0/16"
      subnets = {
        db1 = { cidr_block = "10.20.64.0/24", availability_zone = "ca-central-1a" }
        db2 = { cidr_block = "10.20.65.0/24", availability_zone = "ca-central-1b" }
      }
    }
  }
  expect_failures = [var.database_tier]
}

run "dynamodb_gateway_endpoint_refused" {
  command = plan
  variables {
    dynamodb_gateway_endpoint = {
      vpc_id          = "vpc-0123456789abcdef0"
      route_table_ids = ["rtb-0aaaaaaaaaaaaaaa1"]
      policy_json     = "{}"
    }
  }
  expect_failures = [var.dynamodb_gateway_endpoint]
}
