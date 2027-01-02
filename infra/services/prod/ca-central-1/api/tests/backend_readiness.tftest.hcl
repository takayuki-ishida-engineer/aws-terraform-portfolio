# Offline synthetic values. No link, target or certificate was read.
mock_provider "aws" {}

variables {
  aws_account_id             = "000000000000"
  project                    = "fixture"
  feature_plan               = "ESSENTIALS"
  callback_urls              = ["https://client.example.invalid/callback"]
  logout_urls                = ["https://client.example.invalid/logout"]
  default_redirect_uri       = "https://client.example.invalid/callback"
  resource_server_identifier = "portfolio-api"
  scopes                     = { read = "Read approved records", write = "Write approved records" }
  approved_scope_names       = ["read"]
  mfa_configuration          = "ON"
  password_minimum_length    = 14
  access_token_minutes       = 15
  id_token_minutes           = 15
  refresh_token_hours        = 8
  scope                      = { project = "fixture", partition = "aws", environment = "prod", region = "ca-central-1", account_id = "000000000000" }
  certificate_ref = {
    status            = "READY"
    section           = "backend-client"
    certificate_arn   = "arn:aws:acm:ca-central-1:000000000000:certificate/00000000-0000-0000-0000-000000000004"
    parameter_name    = "/fixture/prod/ca-central-1/pki/backend-client-certificate-arn"
    parameter_version = 2
    receipt_sha256    = "1111111111111111111111111111111111111111111111111111111111111111"
    not_after         = "2027-04-01T00:00:00Z"
  }
  backend_readback = {
    vpc_link_id             = "abc123"
    vpc_link_status         = "AVAILABLE"
    healthy_targets_by_zone = { "cac1-az1" = 1, "cac1-az2" = 2 }
    certificate_receipt     = "1111111111111111111111111111111111111111111111111111111111111111"
    read_at                 = "2027-01-04T09:00:00Z"
    evaluated_at            = "2027-01-04T09:10:00Z"
    evidence_sha256         = "2222222222222222222222222222222222222222222222222222222222222222"
  }
}

run "complete_readback" {
  command = plan
  assert {
    condition     = output.backend_ready.status == "PATH_READY" && !output.backend_ready.activation_permitted
    error_message = "A complete readback makes the path ready and activates nothing."
  }
}

run "missing_readback_blocks" {
  command = plan
  variables {
    backend_readback = null
  }
  assert {
    condition     = output.backend_ready.status == "BLOCKED" && output.backend_ready.problems[0] == "READBACK_MISSING"
    error_message = "Silence is not readiness."
  }
}

run "inactive_link_with_one_zone_blocks" {
  command = plan
  variables {
    backend_readback = {
      vpc_link_id             = "abc123"
      vpc_link_status         = "INACTIVE"
      healthy_targets_by_zone = { "cac1-az1" = 3 }
      certificate_receipt     = "3333333333333333333333333333333333333333333333333333333333333333"
      read_at                 = "2027-01-04T09:00:00Z"
      evaluated_at            = "2027-01-04T09:10:00Z"
      evidence_sha256         = "2222222222222222222222222222222222222222222222222222222222222222"
    }
  }
  assert {
    condition     = join(",", output.backend_ready.problems) == "VPC_LINK_INACTIVE,ZONE_WITHOUT_HEALTHY_TARGET,CERTIFICATE_REFERENCE_MISSING_OR_OTHER"
    error_message = "Every problem of the path must be named."
  }
}

run "expired_certificate_blocks" {
  command = plan
  variables {
    certificate_ref = {
      status            = "READY"
      section           = "backend-client"
      certificate_arn   = "arn:aws:acm:ca-central-1:000000000000:certificate/00000000-0000-0000-0000-000000000004"
      parameter_name    = "/fixture/prod/ca-central-1/pki/backend-client-certificate-arn"
      parameter_version = 2
      receipt_sha256    = "1111111111111111111111111111111111111111111111111111111111111111"
      not_after         = "2027-01-04T09:10:00Z"
    }
  }
  assert {
    condition     = output.backend_ready.status == "BLOCKED" && join(",", output.backend_ready.problems) == "CERTIFICATE_EXPIRED_OR_TIME_UNKNOWN"
    error_message = "A certificate that ends at the time of the readback opens no path."
  }
}

run "old_readback_is_refused" {
  command = plan
  variables {
    backend_readback = {
      vpc_link_id             = "abc123"
      vpc_link_status         = "AVAILABLE"
      healthy_targets_by_zone = { "cac1-az1" = 1, "cac1-az2" = 1 }
      certificate_receipt     = "1111111111111111111111111111111111111111111111111111111111111111"
      read_at                 = "2027-01-04T09:00:00Z"
      evaluated_at            = "2027-01-04T09:16:00Z"
      evidence_sha256         = "2222222222222222222222222222222222222222222222222222222222222222"
    }
  }
  expect_failures = [var.backend_readback]
}

run "uninitialized_reference_is_refused" {
  command = plan
  variables {
    certificate_ref = {
      status            = "READY"
      section           = "backend-client"
      certificate_arn   = "UNINITIALIZED"
      parameter_name    = "/fixture/prod/ca-central-1/pki/backend-client-certificate-arn"
      parameter_version = 1
      receipt_sha256    = "1111111111111111111111111111111111111111111111111111111111111111"
      not_after         = "2027-04-01T00:00:00Z"
    }
  }
  expect_failures = [var.certificate_ref]
}

run "zero_or_foreign_certificate_is_refused" {
  command = plan
  variables {
    certificate_ref = {
      status            = "READY"
      section           = "backend-client"
      certificate_arn   = "arn:aws:acm:ca-central-1:000000000000:certificate/00000000-0000-0000-0000-000000000000"
      parameter_name    = "/fixture/prod/ca-central-1/pki/backend-client-certificate-arn"
      parameter_version = 2
      receipt_sha256    = "1111111111111111111111111111111111111111111111111111111111111111"
      not_after         = "2027-04-01T00:00:00Z"
    }
  }
  expect_failures = [var.certificate_ref]
}

run "certificate_of_the_other_section_is_refused" {
  command = plan
  variables {
    certificate_ref = {
      status            = "READY"
      section           = "origin-client"
      certificate_arn   = "arn:aws:acm:us-east-1:000000000000:certificate/00000000-0000-0000-0000-000000000002"
      parameter_name    = "/fixture/prod/ca-central-1/pki/origin-client-certificate-arn"
      parameter_version = 2
      receipt_sha256    = "1111111111111111111111111111111111111111111111111111111111111111"
      not_after         = "2027-04-01T00:00:00Z"
    }
  }
  expect_failures = [var.certificate_ref]
}
