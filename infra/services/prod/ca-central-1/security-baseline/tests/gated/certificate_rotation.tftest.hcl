# gate certificate-rotation.tf var.certificate_design == null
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
}

run "sections_are_wired_and_silent" {
  command = plan
  assert {
    condition     = !output.certificate_rotation_candidate.rotation.enabled && alltrue([for s in values(output.certificate_rotation_candidate.rotation.rule_states) : s == "DISABLED"])
    error_message = "No certificate may be issued before the activation."
  }
  assert {
    condition     = output.certificate_rotation_candidate.rotation.sections["origin-client"].region == "us-east-1" && output.certificate_rotation_candidate.rotation.sections["backend-client"].region == "ca-central-1"
    error_message = "CloudFront and API Gateway read their certificates in different Regions."
  }
  assert {
    condition     = length(output.certificate_rotation_candidate.evidence_writers) == 4
    error_message = "The storage root needs the four writer roles."
  }
}

run "section_without_a_name_is_refused" {
  command = plan
  variables {
    certificate_design = {
      root_ca_arn  = "arn:aws:acm-pca:ca-central-1:000000000000:certificate-authority/00000000-0000-0000-0000-000000000001"
      authorities  = { origin-client = { organization = "Synthetic Portfolio", common_name = "Portfolio origin client CA", validity_days = 1825 } }
      common_names = {}
      artifact     = { s3_bucket = "project-prod-s3-artifacts", s3_key = "lambda/certificate-rotation.zip", s3_object_version = "synthetic-v1" }
      keys = {
        evidence   = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000004"
        operations = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000003"
        logs       = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000001"
      }
    }
  }
  expect_failures = [var.certificate_design]
}
