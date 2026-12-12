# Pre-implementation native test candidate (not run). Mock provider only; synthetic
# account 000000000000.
mock_provider "aws" {
  mock_data "aws_iam_policy_document" {
    defaults = { json = "{\"Version\":\"2012-10-17\",\"Statement\":[]}" }
  }
}

variables {
  project        = "test"
  aws_account_id = "000000000000"
}

run "inert_by_default" {
  command = plan

  assert {
    condition     = length(output.s3_inventory) == 0
    error_message = "s3_inventory = null must create nothing."
  }
}

run "dev_inventory" {
  command = plan
  variables {
    s3_inventory = {
      kms_key_arns = {
        data     = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000001"
        audit    = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000002"
        artifact = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000003"
      }
    }
  }

  assert {
    condition     = length(output.s3_inventory.inventory.buckets) == 7 && output.s3_inventory.inventory.buckets["audit"].object_lock == null
    error_message = "DEV creates the seven purpose buckets without Object Lock."
  }
  assert {
    condition     = output.s3_inventory.inventory.consumer_bindings["api.mtls_truststore_uri"] == "s3://test-dev-s3-mtls-truststore/truststore.pem"
    error_message = "The truststore binding points at the versioned truststore bucket."
  }
}

run "rejects_unknown_access_purpose" {
  command = plan
  variables {
    s3_inventory = {
      kms_key_arns = {
        data     = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000001"
        audit    = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000002"
        artifact = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000003"
      }
      access = { tfstate = { readers = [] } }
    }
  }
  expect_failures = [var.s3_inventory]
}
