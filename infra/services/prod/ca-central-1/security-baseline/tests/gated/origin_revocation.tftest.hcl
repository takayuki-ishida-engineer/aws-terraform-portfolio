# gate certificate-rotation.tf var.certificate_design == null
# gate origin-revocation.tf var.origin_revocation == null
# Offline plan behind the gate. The repository keeps the gate closed.
mock_provider "aws" {}

variables {
  scope = { project = "project", environment = "prod", partition = "aws", account_id = "000000000000", region = "ca-central-1" }
  certificate_design = {
    root_ca_arn = "arn:aws:acm-pca:ca-central-1:000000000000:certificate-authority/00000000-0000-0000-0000-000000000001"
    authorities = {
      origin-client  = { organization = "Synthetic Portfolio", common_name = "Portfolio origin client CA", validity_days = 1825 }
      backend-client = { organization = "Synthetic Portfolio", common_name = "Portfolio backend client CA", validity_days = 1825 }
    }
    common_names = { origin-client = "origin-client.project-prod", backend-client = "backend-client.project-prod" }
    artifact     = { s3_bucket = "project-prod-s3-artifacts", s3_key = "lambda/certificate-rotation.zip", s3_object_version = "synthetic-v1" }
    truststore   = { kms_key_arn = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000004" }
    keys = {
      evidence   = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000004"
      operations = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000003"
      logs       = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000001"
    }
  }
  origin_revocation = {
    target            = "origin.example.invalid"
    boundary_arn      = "arn:aws:iam::000000000000:policy/project-prod-policy-origin"
    sender_key        = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000099"
    sender_table_arn  = "arn:aws:dynamodb:ca-central-1:000000000000:table/project-prod-ddb-sender"
    bucket            = "project-prod-s3-artifacts"
    object_key        = "origin-control/bundle.zip"
    object_version    = "offline-fixture"
    code_hash         = "AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA="
    administrator_arn = "arn:aws:iam::000000000000:role/project-prod-role-key-admin"
  }
}

run "two_distinct_issuers_no_start" {
  command = plan
  assert {
    condition     = !output.origin_revocation_candidate.activation && output.origin_revocation_candidate.sender_required && output.origin_revocation_candidate.reserved == 10 && join(",", output.origin_revocation_candidate.lanes) == "A,B"
    error_message = "Each lane needs its own issuer and installer. No automatic invocation."
  }
}

run "missing_rotation_denied" {
  command = plan
  variables {
    certificate_design = null
  }
  expect_failures = [var.origin_revocation]
}
