# Offline synthetic only. Not proof of an issuer or an operational signature.
mock_provider "aws" {}
variables {
  scope = { "project" = "fixture", "partition" = "aws", "environment" = "prod", "region" = "ca-central-1", "account_id" = "000000000000" }
}
run "input_required" {
  command = plan
  assert {
    condition     = output.compute_receipt_check.status == "INPUT_REQUIRED" && !output.compute_receipt_check.activation_permitted
    error_message = "Absent metadata must not become ready."
  }
}
run "synthetic_matching_projection_still_blocked" {
  command = plan
  variables {
    prepared          = { "name" = "fixture-prod-ec2", "ami_id" = "ami-00000000000000001", "instance_type" = "t4g.medium", "private_subnet_ids" = ["subnet-00000001", "subnet-00000002"], "security_group_ids" = ["sg-00000001"], "instance_profile_arn" = "arn:aws:iam::000000000000:instance-profile/fixture-prod-profile", "min_size" = 2, "desired_capacity" = 2, "max_size" = 4 }
    lt_version        = 1
    compute_reference = { "generation" = "synthetic-generation-1", "ami_owner" = "000000000000", "manifest_sha256" = "e51f692b48e38fe6e27b79af4954f1b5ea4a43180400ddcec468c76f51bd5727", "ami_id" = "ami-00000000000000001", "ami_arch" = "arm64", "zone_by_private_subnet" = { "subnet-00000001" = "cac1-az1", "subnet-00000002" = "cac1-az2" }, "allowed_sg_ids" = ["sg-00000001"], "profile_arn" = "arn:aws:iam::000000000000:instance-profile/fixture-prod-profile", "lt_version" = 1, "key_ref_id" = "fake-key", "backend_ref_id" = "fake-backend" }
    verified_ami      = { "manifest_json" = "{\"scope\":{\"project\":\"fixture\",\"partition\":\"aws\",\"environment\":\"prod\",\"region\":\"ca-central-1\",\"account_id\":\"000000000000\"},\"schema\":\"ec2-packer-ami-v1\",\"architecture\":\"arm64\",\"ami_id\":\"ami-00000000000000001\",\"source_ami_id\":\"ami-00000000000000002\",\"patch_manifest_sha256\":\"bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb\",\"provenance_sha256\":\"cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc\"}", "manifest_sha256" = "e51f692b48e38fe6e27b79af4954f1b5ea4a43180400ddcec468c76f51bd5727" }
    binding_witness   = { "scope" = { "project" = "fixture", "partition" = "aws", "environment" = "prod", "region" = "ca-central-1", "account_id" = "000000000000" }, "generation" = "synthetic-generation-1", "producer" = "synthetic-producer", "reviewer" = "synthetic-reviewer", "receipt_id" = "synthetic-receipt", "evaluated_at" = "2000-01-01T00:00:01Z", "valid_from" = "2000-01-01T00:00:00Z", "valid_until" = "2000-01-02T00:00:00Z", "input_sha256" = "6fd2d7c0112ed1278075d3f8df32fd25657ecd16a3a43eb66910b55468711987" }
  }
  assert {
    condition     = output.compute_receipt_check.status == "BLOCKED" && !output.compute_receipt_check.activation_permitted
    error_message = "Even a matching offline projection cannot authorize activation."
  }
}
run "different_generation_digest" {
  command = plan
  variables {
    prepared          = { "name" = "fixture-prod-ec2", "ami_id" = "ami-00000000000000001", "instance_type" = "t4g.medium", "private_subnet_ids" = ["subnet-00000001", "subnet-00000002"], "security_group_ids" = ["sg-00000001"], "instance_profile_arn" = "arn:aws:iam::000000000000:instance-profile/fixture-prod-profile", "min_size" = 2, "desired_capacity" = 2, "max_size" = 4 }
    lt_version        = 1
    compute_reference = { "generation" = "synthetic-generation-1", "ami_owner" = "000000000000", "manifest_sha256" = "e51f692b48e38fe6e27b79af4954f1b5ea4a43180400ddcec468c76f51bd5727", "ami_id" = "ami-00000000000000001", "ami_arch" = "arm64", "zone_by_private_subnet" = { "subnet-00000001" = "cac1-az1", "subnet-00000002" = "cac1-az2" }, "allowed_sg_ids" = ["sg-00000001"], "profile_arn" = "arn:aws:iam::000000000000:instance-profile/fixture-prod-profile", "lt_version" = 1, "key_ref_id" = "fake-key", "backend_ref_id" = "fake-backend" }
    verified_ami      = { "manifest_json" = "{\"scope\":{\"project\":\"fixture\",\"partition\":\"aws\",\"environment\":\"prod\",\"region\":\"ca-central-1\",\"account_id\":\"000000000000\"},\"schema\":\"ec2-packer-ami-v1\",\"architecture\":\"arm64\",\"ami_id\":\"ami-00000000000000001\",\"source_ami_id\":\"ami-00000000000000002\",\"patch_manifest_sha256\":\"bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb\",\"provenance_sha256\":\"cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc\"}", "manifest_sha256" = "e51f692b48e38fe6e27b79af4954f1b5ea4a43180400ddcec468c76f51bd5727" }
    binding_witness   = { "scope" = { "project" = "fixture", "partition" = "aws", "environment" = "prod", "region" = "ca-central-1", "account_id" = "000000000000" }, "generation" = "synthetic-generation-1", "producer" = "synthetic-producer", "reviewer" = "synthetic-reviewer", "receipt_id" = "synthetic-receipt", "evaluated_at" = "2000-01-01T00:00:01Z", "valid_from" = "2000-01-01T00:00:00Z", "valid_until" = "2000-01-02T00:00:00Z", "input_sha256" = "0000000000000000000000000000000000000000000000000000000000000000" }
  }
  expect_failures = [output.compute_receipt_check]
}
run "expiry_boundary_is_exclusive" {
  command = plan
  variables {
    prepared          = { "name" = "fixture-prod-ec2", "ami_id" = "ami-00000000000000001", "instance_type" = "t4g.medium", "private_subnet_ids" = ["subnet-00000001", "subnet-00000002"], "security_group_ids" = ["sg-00000001"], "instance_profile_arn" = "arn:aws:iam::000000000000:instance-profile/fixture-prod-profile", "min_size" = 2, "desired_capacity" = 2, "max_size" = 4 }
    lt_version        = 1
    compute_reference = { "generation" = "synthetic-generation-1", "ami_owner" = "000000000000", "manifest_sha256" = "e51f692b48e38fe6e27b79af4954f1b5ea4a43180400ddcec468c76f51bd5727", "ami_id" = "ami-00000000000000001", "ami_arch" = "arm64", "zone_by_private_subnet" = { "subnet-00000001" = "cac1-az1", "subnet-00000002" = "cac1-az2" }, "allowed_sg_ids" = ["sg-00000001"], "profile_arn" = "arn:aws:iam::000000000000:instance-profile/fixture-prod-profile", "lt_version" = 1, "key_ref_id" = "fake-key", "backend_ref_id" = "fake-backend" }
    verified_ami      = { "manifest_json" = "{\"scope\":{\"project\":\"fixture\",\"partition\":\"aws\",\"environment\":\"prod\",\"region\":\"ca-central-1\",\"account_id\":\"000000000000\"},\"schema\":\"ec2-packer-ami-v1\",\"architecture\":\"arm64\",\"ami_id\":\"ami-00000000000000001\",\"source_ami_id\":\"ami-00000000000000002\",\"patch_manifest_sha256\":\"bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb\",\"provenance_sha256\":\"cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc\"}", "manifest_sha256" = "e51f692b48e38fe6e27b79af4954f1b5ea4a43180400ddcec468c76f51bd5727" }
    binding_witness   = { "scope" = { "project" = "fixture", "partition" = "aws", "environment" = "prod", "region" = "ca-central-1", "account_id" = "000000000000" }, "generation" = "synthetic-generation-1", "producer" = "synthetic-producer", "reviewer" = "synthetic-reviewer", "receipt_id" = "synthetic-receipt", "evaluated_at" = "2000-01-02T00:00:00Z", "valid_from" = "2000-01-01T00:00:00Z", "valid_until" = "2000-01-02T00:00:00Z", "input_sha256" = "6fd2d7c0112ed1278075d3f8df32fd25657ecd16a3a43eb66910b55468711987" }
  }
  expect_failures = [var.binding_witness]
}
