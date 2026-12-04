mock_provider "aws" {}

variables {
  scope = { project = "fixture", environment = "dev", partition = "aws", account_id = "000000000000", region = "ca-central-1" }
}

run "fixed_positive" {
  command = plan
  variables {
    configuration = { name = "fixture-dev-warehouse", kms_key_id = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000001", base_capacity = 8, subnet_ids = ["subnet-00000000", "subnet-00000001", "subnet-00000002"], security_group_ids = ["sg-00000000"], secret_key_id = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000002" }
  }
  assert {
    condition     = !aws_redshiftserverless_workgroup.this["candidate"].publicly_accessible && aws_redshiftserverless_workgroup.this["candidate"].enhanced_vpc_routing && aws_redshiftserverless_namespace.this["candidate"].manage_admin_password && aws_redshiftserverless_namespace.this["candidate"].kms_key_id == var.configuration.kms_key_id
    error_message = "The scoped configuration must produce only its approved synthetic plan boundary."
  }
}

run "unqualified_binding_refused" {
  command = plan
  variables {
    configuration = { name = "fixture-dev-warehouse", kms_key_id = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000001", base_capacity = 8, subnet_ids = ["subnet-00000000", "subnet-00000001", "subnet-00000002"], security_group_ids = ["sg-00000000"], secret_key_id = "alias/aws/redshift" }
  }
  expect_failures = [var.configuration]
}
