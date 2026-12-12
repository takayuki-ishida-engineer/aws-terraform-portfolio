# Pre-implementation native test (mock provider only, synthetic account
# 000000000000). No real AWS call.
mock_provider "aws" {}

variables {
  expected_scope = { environment = "prod", partition = "aws", region = "ca-central-1", account_id = "000000000000" }
  name_prefix    = "test-prod"
  vpc_id         = "vpc-0123456789abcdef0"
  vpc_cidr       = "10.20.0.0/16"
  database_subnets = {
    db1 = { cidr_block = "10.20.64.0/24", availability_zone = "ca-central-1a" }
    db2 = { cidr_block = "10.20.65.0/24", availability_zone = "ca-central-1b" }
  }
}

run "isolated_database_tier" {
  command = plan

  assert {
    condition     = length(aws_subnet.this) == 2 && alltrue([for s in aws_subnet.this : s.map_public_ip_on_launch == false])
    error_message = "Database subnets must never map public IPs."
  }
  assert {
    condition     = length(aws_route_table.this.route) == 0
    error_message = "The database route table must have no managed routes (local route only)."
  }
  assert {
    condition     = aws_subnet.this["db1"].tags["Name"] == "test-prod-a-subnet-db1" && aws_route_table.this.tags["Name"] == "test-prod-rtb-database"
    error_message = "Names must follow the per-AZ naming rule."
  }
  assert {
    condition     = length(aws_route_table_association.this) == 2
    error_message = "Every database subnet must use the database route table."
  }
}

run "rejects_single_az" {
  command = plan

  variables {
    database_subnets = {
      db1 = { cidr_block = "10.20.64.0/24", availability_zone = "ca-central-1a" }
      db2 = { cidr_block = "10.20.65.0/24", availability_zone = "ca-central-1a" }
    }
  }

  expect_failures = [var.database_subnets]
}

run "rejects_cidr_outside_vpc" {
  command = plan

  variables {
    database_subnets = {
      db1 = { cidr_block = "10.21.64.0/24", availability_zone = "ca-central-1a" }
      db2 = { cidr_block = "10.20.65.0/24", availability_zone = "ca-central-1b" }
    }
  }

  expect_failures = [var.database_subnets]
}

run "rejects_wider_than_vpc" {
  command = plan

  variables {
    vpc_cidr = "10.20.64.0/24"
    database_subnets = {
      db1 = { cidr_block = "10.20.0.0/16", availability_zone = "ca-central-1a" }
      db2 = { cidr_block = "10.20.64.0/25", availability_zone = "ca-central-1b" }
    }
  }

  expect_failures = [var.database_subnets]
}
