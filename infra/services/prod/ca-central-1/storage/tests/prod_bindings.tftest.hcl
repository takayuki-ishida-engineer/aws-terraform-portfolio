mock_provider "aws" {}
variables {
  project        = "fixture"
  aws_account_id = "000000000000"
}

run "prod_storage_no_publication" {
  command = plan
  assert {
    condition = (
      length(output.storage_purpose_candidate) == 0 &&
      output.storage_reference_candidate.status == "BLOCKED" &&
      output.storage_reference_candidate.scope.environment == "prod"
    )
    error_message = "No inventory may issue a storage-ref or create an enabled purpose."
  }
}

run "prod_rejects_bucket_wide_data_role" {
  command = plan
  variables {
    s3_inventory = {
      key_ref = { keys = {
        for i, domain in ["logs", "data", "ops", "security", "backup", "eks-secrets"] :
        domain => {
          key_arn    = format("arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-%012d", i + 1)
          alias_name = "alias/fixture-prod-kms-${domain}"
        }
      } }
      access = { data-raw = { readers = ["arn:aws:iam::000000000000:role/fixture-reader"] } }
    }
  }
  expect_failures = [var.s3_inventory]
}

run "w5_absent_prefix_grant_stays_null" {
  command = plan
  assert {
    condition     = output.prefix_policy_candidate == null
    error_message = "No published prefix binding without input."
  }
}

run "w5_no_data_inventory_no_policy" {
  command = plan
  variables {
    aws_account_id = "111111111111" # synthetic only
    prefix_candidate = {
      purpose  = "data-raw", prefix = "approved/events", operation = "read_version",
      role_arn = "arn:aws:iam::111111111111:role/fixture-reader", bucket_key_enabled = false
    }
  }
  expect_failures = [output.prefix_policy_candidate]
}
