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
    configuration = { name = "fixture-dev-os", engine_version = "OpenSearch_2.19", subnet_ids = ["subnet-00000000"], security_group_ids = ["sg-00000000"], key_arn = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000000", master_role_arn = "arn:aws:iam::000000000000:role/fixture-master", access_policy_json = jsonencode({ Version = "2012-10-17", Statement = [{ Effect = "Allow", Principal = { AWS = "arn:aws:iam::000000000000:role/fixture-master" }, Action = "es:ESHttpGet", Resource = "arn:aws:es:ca-central-1:000000000000:domain/fixture-dev-os/*" }] }), instance_type = "t3.small.search", volume_size = 10 }
  }
  assert {
    condition = (
      length(aws_opensearch_domain.this) == 1 && alltrue([for n, d in aws_opensearch_domain.this :
        d.domain_endpoint_options[0].enforce_https && d.node_to_node_encryption[0].enabled &&
        d.encrypt_at_rest[0].enabled && d.advanced_security_options[0].enabled &&
        !d.advanced_security_options[0].internal_user_database_enabled &&
        d.advanced_security_options[0].master_user_options[0].master_user_arn == "arn:aws:iam::000000000000:role/fixture-master" &&
        d.vpc_options[0].subnet_ids == toset(["subnet-00000000"])
      ])
    )
    error_message = "Require a private VPC domain, IAM FGAC and encryption, without internal credentials."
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
    configuration = { name = "fixture-dev-os", engine_version = "OpenSearch_2.19", subnet_ids = ["subnet-00000000"], security_group_ids = ["sg-00000000"], key_arn = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000000", master_role_arn = "arn:aws:iam::000000000000:role/fixture-master", access_policy_json = jsonencode({ Version = "2012-10-17", Statement = [{ Effect = "Allow", Principal = { AWS = "arn:aws:iam::000000000000:role/fixture-master" }, Action = "es:ESHttpGet", Resource = "arn:aws:es:ca-central-1:000000000000:domain/fixture-dev-os/*" }] }), instance_type = "t3.small.search", volume_size = 10 }
  }
  expect_failures = [var.configuration]
}
