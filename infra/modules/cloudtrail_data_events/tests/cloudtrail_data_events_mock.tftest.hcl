# Offline plan of the data event trail with synthetic values and a mock provider.
mock_provider "aws" {}

variables {
  scope                 = { project = "project", environment = "prod", partition = "aws", account_id = "000000000000", region = "ca-central-1" }
  audit_bucket_name     = "project-prod-s3-audit"
  kms_key_arn           = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000000"
  sensitive_bucket_arns = ["arn:aws:s3:::project-prod-s3-app-data", "arn:aws:s3:::project-prod-s3-tfstate"]
  operation_table_arns  = ["arn:aws:dynamodb:ca-central-1:000000000000:table/project-prod-ops-operations"]
}

run "sensitive_data_without_management_events" {
  command = plan
  assert {
    condition     = length(aws_cloudtrail.this.advanced_event_selector) == 3 && !aws_cloudtrail.this.enable_logging && aws_cloudtrail.this.enable_log_file_validation
    error_message = "Objects, items and the secrets endpoint are selected; delivery stays off until activation."
  }
  assert {
    condition = !anytrue(flatten([
      for s in aws_cloudtrail.this.advanced_event_selector : [for f in s.field_selector : contains(try(tolist(f.equals), []), "Management")]
    ]))
    error_message = "Management events belong to the other trail."
  }
  assert {
    condition     = output.expected_trail_arn == "arn:aws:cloudtrail:ca-central-1:000000000000:trail/project-prod-trail-data"
    error_message = "The storage root must be able to name the trail in advance."
  }
}

run "audit_bucket_loop_is_refused" {
  command = plan
  variables {
    sensitive_bucket_arns = ["arn:aws:s3:::project-prod-s3-audit"]
  }
  expect_failures = [var.sensitive_bucket_arns]
}

run "foreign_bucket_is_refused" {
  command = plan
  variables {
    audit_bucket_name = "other-s3-audit"
  }
  expect_failures = [var.audit_bucket_name]
}
