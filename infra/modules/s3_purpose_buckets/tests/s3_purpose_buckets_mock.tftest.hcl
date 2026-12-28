# Pre-implementation native test candidate (not run). Mock provider only; synthetic
# account 000000000000.
mock_provider "aws" {
  mock_data "aws_iam_policy_document" {
    defaults = { json = "{\"Version\":\"2012-10-17\",\"Statement\":[]}" }
  }
}

variables {
  expected_scope = { environment = "dev", partition = "aws", region = "ca-central-1", account_id = "000000000000" }
  name_prefix    = "test-dev"
  buckets = {
    audit = {
      kms_key_arn        = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000001"
      access_log_purpose = "access-logs"
      service_writers = [
        { service = "cloudtrail", source_arns = ["arn:aws:cloudtrail:ca-central-1:000000000000:trail/test-dev-audit-trail"] },
        { service = "config", source_arns = ["arn:aws:config:ca-central-1:000000000000:*"] },
      ]
    }
    access-logs = {
      encryption      = "s3"
      service_writers = [{ service = "access_logs" }]
    }
  }
}

run "names_and_encryption" {
  command = plan

  assert {
    condition     = aws_s3_bucket.this["audit"].bucket == "test-dev-s3-audit" && aws_s3_bucket.this["access-logs"].bucket == "test-dev-s3-access-logs"
    error_message = "Buckets are named <name_prefix>-s3-<purpose>."
  }
  assert {
    condition     = one(one(aws_s3_bucket_server_side_encryption_configuration.this["audit"].rule).apply_server_side_encryption_by_default).sse_algorithm == "aws:kms"
    error_message = "A kms bucket uses SSE-KMS."
  }
  assert {
    condition     = one(aws_s3_bucket_ownership_controls.this["audit"].rule).object_ownership == "BucketOwnerEnforced"
    error_message = "ACLs stay disabled."
  }
  assert {
    condition     = aws_s3_bucket_logging.this["audit"].target_prefix == "audit/"
    error_message = "Access logs go to the named target under the purpose prefix."
  }
  assert {
    condition     = length(output.required_kms_key_policy_statements) == 2
    error_message = "CloudTrail and Config need key policy grants on the audit key."
  }
}

run "rejects_sse_s3_for_data_bucket" {
  command = plan
  variables {
    buckets = { data-raw = { encryption = "s3" } }
  }
  expect_failures = [var.buckets]
}

run "rejects_foreign_key" {
  command = plan
  variables {
    buckets = { data-raw = { kms_key_arn = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000001" } }
  }
  expect_failures = [var.buckets]
}

run "rejects_lock_without_versioning" {
  command = plan
  variables {
    buckets = { audit = {
      kms_key_arn = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000001"
      versioning  = false
      object_lock = { mode = "GOVERNANCE", days = 30 }
    } }
  }
  expect_failures = [var.buckets]
}
