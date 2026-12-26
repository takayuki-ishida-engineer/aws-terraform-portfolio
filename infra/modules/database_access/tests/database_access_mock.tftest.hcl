# Pre-implementation native test candidate (not run). Mock provider only; synthetic
# account 000000000000 and synthetic resource IDs.
mock_provider "aws" {}

variables {
  expected_scope                     = { environment = "dev", partition = "aws", region = "ca-central-1", account_id = "000000000000" }
  name_prefix                        = "test-dev"
  engine                             = "rds_postgresql"
  parameter_group_family             = "postgres17"
  vpc_id                             = "vpc-0123456789abcdef0"
  database_subnet_ids                = { a = "subnet-0123456789abcdef0", b = "subnet-0123456789abcdef1" }
  database_subnet_azs                = { a = "ca-central-1a", b = "ca-central-1b" }
  approved_source_security_group_ids = { "eks-node" = "sg-0123456789abcdef0" }
}

run "rds_boundary" {
  command = plan

  assert {
    condition     = aws_db_subnet_group.this.name == "test-dev-rds-subnets" && length(aws_db_subnet_group.this.subnet_ids) == 2
    error_message = "The subnet group spans the dedicated database subnets."
  }
  assert {
    condition     = aws_security_group.database.name == "test-dev-sg-rds" && length(aws_vpc_security_group_ingress_rule.postgres) == 1
    error_message = "One database security group with one rule per approved source."
  }
  assert {
    condition     = aws_vpc_security_group_ingress_rule.postgres["eks-node"].referenced_security_group_id == "sg-0123456789abcdef0" && aws_vpc_security_group_ingress_rule.postgres["eks-node"].from_port == 5432 && aws_vpc_security_group_ingress_rule.postgres["eks-node"].to_port == 5432 && aws_vpc_security_group_ingress_rule.postgres["eks-node"].cidr_ipv4 == null
    error_message = "Only TCP 5432 from the approved security group, never a CIDR."
  }
  assert {
    condition     = length(aws_db_parameter_group.rds) == 1 && length(aws_rds_cluster_parameter_group.aurora) == 0 && aws_db_parameter_group.rds[0].name == "test-dev-rds-params"
    error_message = "rds_postgresql uses a DB parameter group."
  }
  assert {
    condition     = contains([for p in aws_db_parameter_group.rds[0].parameter : "${p.name}=${p.value}"], "rds.force_ssl=1")
    error_message = "rds.force_ssl=1 must be set."
  }
  assert {
    condition     = output.client_tls_contract.client_sslmode == "verify-full" && output.client_tls_contract.port == 5432
    error_message = "Clients must verify the CA and hostname."
  }
}

run "aurora_boundary" {
  command = plan
  variables {
    engine                 = "aurora_postgresql"
    parameter_group_family = "aurora-postgresql17"
  }

  assert {
    condition     = length(aws_db_parameter_group.rds) == 0 && length(aws_rds_cluster_parameter_group.aurora) == 1 && aws_rds_cluster_parameter_group.aurora[0].name == "test-dev-rds-cluster-params"
    error_message = "aurora_postgresql uses a cluster parameter group."
  }
  assert {
    condition     = contains([for p in aws_rds_cluster_parameter_group.aurora[0].parameter : "${p.name}=${p.value}"], "rds.force_ssl=1")
    error_message = "rds.force_ssl=1 must be set on Aurora too."
  }
}

run "rejects_force_ssl_override" {
  command = plan
  variables {
    additional_static_parameters = { "rds.force_ssl" = "0" }
  }
  expect_failures = [var.additional_static_parameters]
}

run "rejects_single_az" {
  command = plan
  variables {
    database_subnet_azs = { a = "ca-central-1a", b = "ca-central-1a" }
  }
  expect_failures = [var.database_subnet_azs]
}

run "rejects_family_engine_mismatch" {
  command = plan
  variables {
    parameter_group_family = "aurora-postgresql17"
  }
  expect_failures = [var.parameter_group_family]
}

run "rejects_empty_sources" {
  command = plan
  variables {
    approved_source_security_group_ids = {}
  }
  expect_failures = [var.approved_source_security_group_ids]
}
