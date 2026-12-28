# Offline synthetic only. Not proof of an issuer or an operational signature.
mock_provider "aws" {}
variables {
  aws_account_id          = "000000000000"
  project                 = "fixture"
  artifact_key            = "lambda/function.zip"
  artifact_object_version = "synthetic-v1"
  lambda_runtime          = "python3.13"
  lambda_handler          = "main.handler"
  scope                   = { "project" = "fixture", "partition" = "aws", "environment" = "prod", "region" = "ca-central-1", "account_id" = "000000000000" }
}
run "input_required" {
  command = plan
  assert {
    condition     = output.artifact_candidate.status == "INPUT_REQUIRED" && !output.artifact_candidate.activation_permitted
    error_message = "Absent metadata must not become ready."
  }
}
run "synthetic_matching_projection_still_blocked" {
  command = plan
  variables {
    artifact_receipt = { "account_id" = "000000000000", "region" = "ca-central-1", "bucket" = "fixture-prod-s3-artifact", "key" = "lambda/function.zip", "version_id" = "synthetic-v1", "sha256" = "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa", "cmk_arn" = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000001", "generation" = "synthetic-generation-1", "kms_domains" = { "logs" = { "key_arn" = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000000", "alias_name" = "alias/fixture-prod-kms-logs" }, "data" = { "key_arn" = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000001", "alias_name" = "alias/fixture-prod-kms-data" }, "ops" = { "key_arn" = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000002", "alias_name" = "alias/fixture-prod-kms-ops" }, "security" = { "key_arn" = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000003", "alias_name" = "alias/fixture-prod-kms-security" }, "backup" = { "key_arn" = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000004", "alias_name" = "alias/fixture-prod-kms-backup" }, "eks-secrets" = { "key_arn" = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000005", "alias_name" = "alias/fixture-prod-kms-eks-secrets" } } }
    binding_witness  = { "scope" = { "project" = "fixture", "partition" = "aws", "environment" = "prod", "region" = "ca-central-1", "account_id" = "000000000000" }, "generation" = "synthetic-generation-1", "producer" = "synthetic-producer", "reviewer" = "synthetic-reviewer", "receipt_id" = "synthetic-receipt", "evaluated_at" = "2000-01-01T00:00:01Z", "valid_from" = "2000-01-01T00:00:00Z", "valid_until" = "2000-01-02T00:00:00Z", "input_sha256" = "a53bb50705770bb1572c5767ca5e3fc9a211b4aaa51a93923a5740616ede525e" }
  }
  assert {
    condition     = output.artifact_candidate.status == "BLOCKED" && !output.artifact_candidate.activation_permitted
    error_message = "Even a matching offline projection cannot authorize activation."
  }
}
run "different_generation_digest" {
  command = plan
  variables {
    artifact_receipt = { "account_id" = "000000000000", "region" = "ca-central-1", "bucket" = "fixture-prod-s3-artifact", "key" = "lambda/function.zip", "version_id" = "synthetic-v1", "sha256" = "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa", "cmk_arn" = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000001", "generation" = "synthetic-generation-1", "kms_domains" = { "logs" = { "key_arn" = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000000", "alias_name" = "alias/fixture-prod-kms-logs" }, "data" = { "key_arn" = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000001", "alias_name" = "alias/fixture-prod-kms-data" }, "ops" = { "key_arn" = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000002", "alias_name" = "alias/fixture-prod-kms-ops" }, "security" = { "key_arn" = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000003", "alias_name" = "alias/fixture-prod-kms-security" }, "backup" = { "key_arn" = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000004", "alias_name" = "alias/fixture-prod-kms-backup" }, "eks-secrets" = { "key_arn" = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000005", "alias_name" = "alias/fixture-prod-kms-eks-secrets" } } }
    binding_witness  = { "scope" = { "project" = "fixture", "partition" = "aws", "environment" = "prod", "region" = "ca-central-1", "account_id" = "000000000000" }, "generation" = "synthetic-generation-1", "producer" = "synthetic-producer", "reviewer" = "synthetic-reviewer", "receipt_id" = "synthetic-receipt", "evaluated_at" = "2000-01-01T00:00:01Z", "valid_from" = "2000-01-01T00:00:00Z", "valid_until" = "2000-01-02T00:00:00Z", "input_sha256" = "0000000000000000000000000000000000000000000000000000000000000000" }
  }
  expect_failures = [output.artifact_candidate]
}
run "expiry_boundary_is_exclusive" {
  command = plan
  variables {
    artifact_receipt = { "account_id" = "000000000000", "region" = "ca-central-1", "bucket" = "fixture-prod-s3-artifact", "key" = "lambda/function.zip", "version_id" = "synthetic-v1", "sha256" = "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa", "cmk_arn" = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000001", "generation" = "synthetic-generation-1", "kms_domains" = { "logs" = { "key_arn" = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000000", "alias_name" = "alias/fixture-prod-kms-logs" }, "data" = { "key_arn" = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000001", "alias_name" = "alias/fixture-prod-kms-data" }, "ops" = { "key_arn" = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000002", "alias_name" = "alias/fixture-prod-kms-ops" }, "security" = { "key_arn" = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000003", "alias_name" = "alias/fixture-prod-kms-security" }, "backup" = { "key_arn" = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000004", "alias_name" = "alias/fixture-prod-kms-backup" }, "eks-secrets" = { "key_arn" = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000005", "alias_name" = "alias/fixture-prod-kms-eks-secrets" } } }
    binding_witness  = { "scope" = { "project" = "fixture", "partition" = "aws", "environment" = "prod", "region" = "ca-central-1", "account_id" = "000000000000" }, "generation" = "synthetic-generation-1", "producer" = "synthetic-producer", "reviewer" = "synthetic-reviewer", "receipt_id" = "synthetic-receipt", "evaluated_at" = "2000-01-02T00:00:00Z", "valid_from" = "2000-01-01T00:00:00Z", "valid_until" = "2000-01-02T00:00:00Z", "input_sha256" = "a53bb50705770bb1572c5767ca5e3fc9a211b4aaa51a93923a5740616ede525e" }
  }
  expect_failures = [var.binding_witness]
}
