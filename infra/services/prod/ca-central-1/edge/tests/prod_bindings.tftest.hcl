# Offline synthetic only. Not proof of an issuer or an operational signature.
mock_provider "aws" {}
variables {
  scope = { "project" = "fixture", "partition" = "aws", "environment" = "prod", "region" = "ca-central-1", "account_id" = "000000000000" }
}
run "input_required" {
  command = plan
  assert {
    condition     = output.origin_receipt_check.status == "INPUT_REQUIRED" && !output.origin_receipt_check.activation_permitted
    error_message = "Absent metadata must not become ready."
  }
}
run "synthetic_matching_projection_still_blocked" {
  command = plan
  variables {
    prepared_origin = { "viewer_domain" = "viewer.example.invalid", "origin_domain" = "origin.example.invalid", "viewer_certificate_arn" = "arn:aws:acm:us-east-1:000000000000:certificate/00000000-0000-0000-0000-000000000001", "origin_client_cert_arn" = "arn:aws:acm:us-east-1:000000000000:certificate/00000000-0000-0000-0000-000000000002", "cache_policy_id" = "4135ea2d-6df8-44a3-9df3-4b5a84be39ad", "origin_request_policy_id" = "b689b0a8-53d0-40ab-baf2-68738e2966ac", "web_acl_arn" = "arn:aws:wafv2:us-east-1:000000000000:global/webacl/test/00000000-0000-0000-0000-000000000009" }
    binding_witness = { "scope" = { "project" = "fixture", "partition" = "aws", "environment" = "prod", "region" = "ca-central-1", "account_id" = "000000000000" }, "generation" = "synthetic-generation-1", "producer" = "synthetic-producer", "reviewer" = "synthetic-reviewer", "receipt_id" = "synthetic-receipt", "evaluated_at" = "2000-01-01T00:00:01Z", "valid_from" = "2000-01-01T00:00:00Z", "valid_until" = "2000-01-02T00:00:00Z", "input_sha256" = "c5a52a69bb98936474b225caac133da7f16966488b8390455fe8d91a4eb478ae" }
  }
  assert {
    condition     = output.origin_receipt_check.status == "BLOCKED" && !output.origin_receipt_check.activation_permitted
    error_message = "Even a matching offline projection cannot authorize activation."
  }
}
run "different_generation_digest" {
  command = plan
  variables {
    prepared_origin = { "viewer_domain" = "viewer.example.invalid", "origin_domain" = "origin.example.invalid", "viewer_certificate_arn" = "arn:aws:acm:us-east-1:000000000000:certificate/00000000-0000-0000-0000-000000000001", "origin_client_cert_arn" = "arn:aws:acm:us-east-1:000000000000:certificate/00000000-0000-0000-0000-000000000002", "cache_policy_id" = "4135ea2d-6df8-44a3-9df3-4b5a84be39ad", "origin_request_policy_id" = "b689b0a8-53d0-40ab-baf2-68738e2966ac", "web_acl_arn" = "arn:aws:wafv2:us-east-1:000000000000:global/webacl/test/00000000-0000-0000-0000-000000000009" }
    binding_witness = { "scope" = { "project" = "fixture", "partition" = "aws", "environment" = "prod", "region" = "ca-central-1", "account_id" = "000000000000" }, "generation" = "synthetic-generation-1", "producer" = "synthetic-producer", "reviewer" = "synthetic-reviewer", "receipt_id" = "synthetic-receipt", "evaluated_at" = "2000-01-01T00:00:01Z", "valid_from" = "2000-01-01T00:00:00Z", "valid_until" = "2000-01-02T00:00:00Z", "input_sha256" = "0000000000000000000000000000000000000000000000000000000000000000" }
  }
  expect_failures = [output.origin_receipt_check]
}
run "expiry_boundary_is_exclusive" {
  command = plan
  variables {
    prepared_origin = { "viewer_domain" = "viewer.example.invalid", "origin_domain" = "origin.example.invalid", "viewer_certificate_arn" = "arn:aws:acm:us-east-1:000000000000:certificate/00000000-0000-0000-0000-000000000001", "origin_client_cert_arn" = "arn:aws:acm:us-east-1:000000000000:certificate/00000000-0000-0000-0000-000000000002", "cache_policy_id" = "4135ea2d-6df8-44a3-9df3-4b5a84be39ad", "origin_request_policy_id" = "b689b0a8-53d0-40ab-baf2-68738e2966ac", "web_acl_arn" = "arn:aws:wafv2:us-east-1:000000000000:global/webacl/test/00000000-0000-0000-0000-000000000009" }
    binding_witness = { "scope" = { "project" = "fixture", "partition" = "aws", "environment" = "prod", "region" = "ca-central-1", "account_id" = "000000000000" }, "generation" = "synthetic-generation-1", "producer" = "synthetic-producer", "reviewer" = "synthetic-reviewer", "receipt_id" = "synthetic-receipt", "evaluated_at" = "2000-01-02T00:00:00Z", "valid_from" = "2000-01-01T00:00:00Z", "valid_until" = "2000-01-02T00:00:00Z", "input_sha256" = "c5a52a69bb98936474b225caac133da7f16966488b8390455fe8d91a4eb478ae" }
  }
  expect_failures = [var.binding_witness]
}
