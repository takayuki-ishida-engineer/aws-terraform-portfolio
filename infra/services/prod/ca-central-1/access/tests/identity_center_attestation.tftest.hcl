# The attestation is no gate: it only states facts, so it can be tested without opening anything.
mock_provider "aws" {}

variables {
  scope = { project = "project", environment = "prod", partition = "aws", account_id = "000000000000", region = "ca-central-1" }
}

run "organization_instance_is_accepted" {
  command = plan
  variables {
    identity_center_attestation = {
      instance_arn     = "arn:aws:sso:::instance/ssoins-0123456789abcdef"
      instance_type    = "ORGANIZATION"
      owner_account_id = "111111111111"
      mfa_mode         = "ALWAYS_ON"
      observed_at      = "2000-01-01T00:00:00Z"
      evidence_sha256  = "0000000000000000000000000000000000000000000000000000000000000000"
    }
  }
  assert {
    condition     = output.people_access_candidate.attested && length(output.people_access_candidate.bounded_profiles) == 0 && !output.people_access_candidate.activation_permitted
    error_message = "An attestation alone creates no access."
  }
}

run "account_instance_is_refused" {
  command = plan
  variables {
    identity_center_attestation = {
      instance_arn     = "arn:aws:sso:::instance/ssoins-0123456789abcdef"
      instance_type    = "ACCOUNT"
      owner_account_id = "000000000000"
      mfa_mode         = "ALWAYS_ON"
      observed_at      = "2000-01-01T00:00:00Z"
      evidence_sha256  = "0000000000000000000000000000000000000000000000000000000000000000"
    }
  }
  expect_failures = [var.identity_center_attestation]
}

run "optional_second_factor_is_refused" {
  command = plan
  variables {
    identity_center_attestation = {
      instance_arn     = "arn:aws:sso:::instance/ssoins-0123456789abcdef"
      instance_type    = "ORGANIZATION"
      owner_account_id = "111111111111"
      mfa_mode         = "CONTEXT_AWARE"
      observed_at      = "2000-01-01T00:00:00Z"
      evidence_sha256  = "0000000000000000000000000000000000000000000000000000000000000000"
    }
  }
  expect_failures = [var.identity_center_attestation]
}
