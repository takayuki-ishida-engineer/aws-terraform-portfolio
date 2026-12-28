# Offline plan of the issuing CAs with synthetic values and a mock provider.
mock_provider "aws" {}

variables {
  scope       = { project = "project", environment = "prod", partition = "aws", account_id = "000000000000", region = "ca-central-1" }
  root_ca_arn = "arn:aws:acm-pca:ca-central-1:000000000000:certificate-authority/00000000-0000-0000-0000-000000000001"
  authorities = {
    origin-client  = { organization = "Synthetic Portfolio", common_name = "Portfolio origin client CA", validity_days = 1825 }
    backend-client = { organization = "Synthetic Portfolio", common_name = "Portfolio backend client CA", validity_days = 1825 }
  }
}

run "one_authority_per_section" {
  command = plan
  assert {
    condition     = join(",", keys(aws_acmpca_certificate_authority.this)) == "backend-client,origin-client" && length(aws_acmpca_certificate.this) == 2
    error_message = "Every client section needs its own CA."
  }
  assert {
    condition     = alltrue([for c in aws_acmpca_certificate.this : c.template_arn == "arn:aws:acm-pca:::template/SubordinateCACertificate_PathLen0/V1" && c.certificate_authority_arn == var.root_ca_arn])
    error_message = "No CA may be created below an issuing CA."
  }
  assert {
    condition     = length(aws_s3_object.truststore) == 0
    error_message = "Without a truststore input nothing is published."
  }
}

run "truststore_belongs_to_the_origin_section" {
  command = plan
  variables {
    truststore = {
      bucket_name = "project-prod-s3-mtls-truststore"
      kms_key_arn = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000004"
    }
  }
  assert {
    condition     = join(",", keys(aws_s3_object.truststore)) == "origin-client" && aws_s3_object.truststore["origin-client"].server_side_encryption == "aws:kms"
    error_message = "Only the origin client CA is published for the API domain."
  }
}

run "private_key_in_the_truststore_is_refused" {
  command = plan
  variables {
    truststore = {
      bucket_name     = "project-prod-s3-mtls-truststore"
      kms_key_arn     = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000004"
      previous_ca_pem = ["-----BEGIN CERTIFICATE-----\nsynthetic\n-----END CERTIFICATE-----\nPRIVATE KEY"]
    }
  }
  expect_failures = [var.truststore]
}

run "shared_common_name_is_refused" {
  command = plan
  variables {
    authorities = {
      origin-client  = { organization = "Synthetic Portfolio", common_name = "Portfolio CA", validity_days = 1825 }
      backend-client = { organization = "Synthetic Portfolio", common_name = "portfolio ca", validity_days = 1825 }
    }
  }
  expect_failures = [var.authorities]
}

run "unknown_section_is_refused" {
  command = plan
  variables {
    authorities = { viewer = { organization = "Synthetic Portfolio", common_name = "Portfolio viewer CA", validity_days = 1825 } }
  }
  expect_failures = [var.authorities]
}
