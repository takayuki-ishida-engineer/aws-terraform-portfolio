# Offline plan of the audit and evidence destinations. Synthetic account 000000000000; no credential, network or State.
mock_provider "aws" {
  mock_data "aws_iam_policy_document" {
    defaults = { json = "{\"Version\":\"2012-10-17\",\"Statement\":[]}" }
  }
}

variables {
  project        = "test"
  aws_account_id = "000000000000"
  s3_inventory = {
    key_ref = { keys = {
      for i, domain in ["logs", "data", "ops", "security", "backup", "eks-secrets"] :
      domain => {
        key_arn    = format("arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-%012d", i + 1)
        alias_name = "alias/test-prod-kms-${domain}"
      }
    } }
    trail_arns = [
      "arn:aws:cloudtrail:ca-central-1:000000000000:trail/test-prod-audit-trail",
      "arn:aws:cloudtrail:ca-central-1:000000000000:trail/test-prod-trail-data",
    ]
    security_logs = {
      evidence_readers = ["arn:aws:iam::000000000000:role/test-prod-role-investigator"]
      evidence_writers = ["arn:aws:iam::000000000000:role/test-prod-role-sec-evidence"]
    }
  }
}

run "five_more_buckets" {
  command = plan
  assert {
    condition     = length(output.s3_inventory.inventory.buckets) == 12 && output.s3_inventory.inventory.buckets["lb-logs"].encryption == "s3"
    error_message = "The seven purpose buckets stay, and five destinations join them."
  }
  assert {
    condition     = output.audit_delivery_reference_candidate.config_delivery.bucket_name == "test-prod-s3-config-delivery" && output.audit_delivery_reference_candidate.config_delivery.object_lock == null
    error_message = "AWS Config needs a destination without Object Lock."
  }
  assert {
    condition     = output.s3_inventory.inventory.consumer_bindings["security-baseline.audit_logging.config_channel_bucket"] == "test-prod-s3-config-delivery"
    error_message = "The binding must name the destination of AWS Config, not the locked audit bucket."
  }
  assert {
    condition = (
      output.storage_purpose_candidate.inventory["evidence"].readers == toset(["arn:aws:iam::000000000000:role/test-prod-role-investigator"]) &&
      output.storage_purpose_candidate.inventory["evidence"].writers == toset(["arn:aws:iam::000000000000:role/test-prod-role-sec-evidence"])
    )
    error_message = "The inventory must show the roles that the bucket policy names."
  }
  assert {
    condition     = output.s3_inventory.inventory.buckets["evidence"].object_lock.mode == "GOVERNANCE" && output.storage_reference_candidate.kms_domain_by_purpose["evidence"] == "security"
    error_message = "Evidence must be locked and use the security key."
  }
}

run "second_config_destination_is_refused" {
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
      config_source_arns = ["arn:aws:config:ca-central-1:000000000000:*"]
      security_logs      = { evidence_writers = ["arn:aws:iam::000000000000:role/test-prod-role-sec-evidence"] }
    }
  }
  expect_failures = [var.s3_inventory]
}

run "unprotected_evidence_writer_is_refused" {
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
      security_logs = { evidence_writers = ["arn:aws:iam::000000000000:role/test-prod-role-app"] }
    }
  }
  expect_failures = [var.s3_inventory]
}

run "evidence_without_its_writer_is_refused" {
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
      security_logs = { evidence_writers = [] }
    }
  }
  expect_failures = [var.s3_inventory]
}
