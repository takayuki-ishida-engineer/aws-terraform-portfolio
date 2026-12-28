# Pre-implementation native test: the database access candidate stays inert under the
# M2a rule (mock provider, synthetic account 000000000000). The database subnets and
# the DynamoDB gateway endpoint moved to the network root (network/data-tier.tf).
mock_provider "aws" {}

variables {
  scope = {
    project     = "project"
    environment = "prod"
    partition   = "aws"
    account_id  = "000000000000"
    region      = "ca-central-1"
  }
}

run "database_access_inert_by_default" {
  command = plan
  assert {
    condition     = length(output.database_access_candidate) == 0
    error_message = "No database access candidate may be created while its input is null."
  }
}

run "database_access_refused" {
  command = plan
  variables {
    database_access = {
      engine                             = "aurora_postgresql"
      parameter_group_family             = "aurora-postgresql17"
      vpc_id                             = "vpc-0123456789abcdef0"
      database_subnet_ids                = { db1 = "subnet-0aaaaaaaaaaaaaaa1", db2 = "subnet-0aaaaaaaaaaaaaaa2" }
      database_subnet_azs                = { db1 = "ca-central-1a", db2 = "ca-central-1b" }
      approved_source_security_group_ids = { workloads = "sg-0aaaaaaaaaaaaaaa1" }
    }
  }
  expect_failures = [var.database_access]
}
