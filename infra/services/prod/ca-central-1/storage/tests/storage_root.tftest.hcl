# Native mock plan test of the PROD bucket inventory. Synthetic account 000000000000; no credential, network or State.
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

run "prod_inventory" {
  command = plan
  variables {
    s3_inventory = {
      key_ref = { keys = {
        for i, domain in ["logs", "data", "ops", "security", "backup", "eks-secrets"] :
        domain => {
          key_arn    = format("arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-%012d", i + 1)
          alias_name = "alias/test-prod-kms-${domain}"
        }
      } }
    }
  }

  assert {
    condition     = length(output.s3_inventory.inventory.buckets) == 7
    error_message = "PROD plans the seven purpose buckets."
  }
  assert {
    condition = (
      join(",", [for purpose, bucket in output.s3_inventory.inventory.buckets : purpose if bucket.object_lock != null]) == "audit" &&
      output.s3_inventory.inventory.buckets["audit"].object_lock.mode == "GOVERNANCE" &&
      output.s3_inventory.inventory.buckets["audit"].object_lock.days == 365
    )
    error_message = "Only the audit bucket has an Object Lock: GOVERNANCE for 365 days."
  }
  assert {
    condition     = output.s3_inventory.inventory.consumer_bindings["api.mtls_truststore_uri"] == "s3://test-prod-s3-mtls-truststore/truststore.pem"
    error_message = "The truststore binding points at the versioned truststore bucket."
  }
  assert {
    condition     = output.s3_inventory.inventory.consumer_bindings["security-baseline.audit_logging.config_channel_bucket"] == null
    error_message = "Without an unlocked destination there is no channel bucket for AWS Config."
  }
}

run "rejects_unknown_access_purpose" {
  command = plan
  variables {
    s3_inventory = {
      key_ref = { keys = {
        for i, domain in ["logs", "data", "ops", "security", "backup", "eks-secrets"] :
        domain => {
          key_arn    = format("arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-%012d", i + 1)
          alias_name = "alias/test-prod-kms-${domain}"
        }
      } }
      access = { tfstate = { readers = [] } }
    }
  }
  expect_failures = [var.s3_inventory]
}

run "former_keys_per_bucket_are_refused" {
  command = plan
  variables {
    s3_inventory = {
      key_ref = { keys = {
        for i, purpose in ["audit", "app-data", "data-raw", "data-processed", "data-artifacts", "mtls-truststore"] :
        purpose => {
          key_arn    = format("arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-%012d", i + 1)
          alias_name = "alias/test-prod-kms-${purpose}"
        }
      } }
    }
  }
  expect_failures = [var.s3_inventory]
}
