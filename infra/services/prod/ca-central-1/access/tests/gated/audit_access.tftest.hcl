# gate identity-center.tf var.audit_access == null
mock_provider "aws" {}

variables {
  scope = { project = "project", environment = "prod", partition = "aws", account_id = "000000000000", region = "ca-central-1" }
  identity_center_attestation = {
    instance_arn     = "arn:aws:sso:::instance/ssoins-0123456789abcdef"
    instance_type    = "ORGANIZATION"
    owner_account_id = "111111111111"
    mfa_mode         = "ALWAYS_ON"
    observed_at      = "2000-01-01T00:00:00Z"
    evidence_sha256  = "0000000000000000000000000000000000000000000000000000000000000000"
  }
  audit_access = {
    evidence_bucket_arns = ["arn:aws:s3:::project-prod-s3-evidence", "arn:aws:s3:::project-prod-s3-audit", "arn:aws:s3:::project-prod-s3-network-logs"]
    evidence_key_arns    = ["arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000000"]
    access_host_name     = "project-prod-ec2-bastion"
  }
}

run "two_read_only_profiles" {
  command = plan
  assert {
    condition     = length(output.people_access_candidate.audit_profiles) == 1 && !output.people_access_candidate.activation_permitted
    error_message = "The auditor and investigator profiles are planned without an assignment."
  }
}

run "unattested_instance_is_refused" {
  command = plan
  variables {
    identity_center_attestation = null
  }
  expect_failures = [var.audit_access]
}
