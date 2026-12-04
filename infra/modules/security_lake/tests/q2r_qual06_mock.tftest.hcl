mock_provider "aws" {}

variables {
  scope = { "project" : "fixture", "environment" : "dev", "partition" : "aws", "region" : "ca-central-1", "account_id" : "000000000000" }
}

run "synthetic_cmk_with_org_trail" {
  command = plan
  variables {
    configuration = {
      "key_arn" : "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000001",
      "registration_role_arn" : "arn:aws:iam::000000000000:role/fixture-dev-security-lake",
      "retention_days" : 30,
      "mode" : "create",
      "org_trail_arn" : "arn:aws:cloudtrail:ca-central-1:000000000000:trail/fixture-org-trail"
    }
  }
  assert {
    condition     = one(one(aws_securitylake_data_lake.this["candidate"].configuration).encryption_configuration).kms_key_id == "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000001"
    error_message = "The synthetic lake must use the explicit regional CMK."
  }
}

run "existing_lake_does_not_create" {
  command = plan
  variables {
    configuration = {
      "mode" : "existing",
      "existing_ref" : "fixture-existing-security-lake"
    }
  }
  assert {
    condition     = length(aws_securitylake_data_lake.this) == 0 && output.data_lake_arn == null
    error_message = "An existing lake must remain read-only."
  }
}

run "reject_missing_org_trail" {
  command = plan
  variables {
    configuration = {
      "key_arn" : "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000001",
      "registration_role_arn" : "arn:aws:iam::000000000000:role/fixture-dev-security-lake",
      "retention_days" : 30,
      "mode" : "create"
    }
  }
  expect_failures = [var.configuration]
}

run "reject_unapproved_default_key" {
  command = plan
  variables {
    configuration = {
      "key_arn" : "S3_MANAGED_KEY",
      "registration_role_arn" : "arn:aws:iam::000000000000:role/fixture-dev-security-lake",
      "retention_days" : 30,
      "mode" : "create",
      "org_trail_arn" : "arn:aws:cloudtrail:ca-central-1:000000000000:trail/fixture-org-trail"
    }
  }
  expect_failures = [var.configuration]
}
