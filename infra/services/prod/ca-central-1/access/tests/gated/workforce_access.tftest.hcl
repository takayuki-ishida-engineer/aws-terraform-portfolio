# gate main.tf.json var.configuration == null
# Offline plan behind the gate: developer, operator and access administrator of the PROD account. The repository keeps every gate closed. All identifiers are dummies.
mock_provider "aws" {}

variables {
  scope = { project = "project", environment = "prod", partition = "aws", account_id = "111111111111", region = "ca-central-1" }
  identity_center_attestation = {
    instance_arn     = "arn:aws:sso:::instance/ssoins-0123456789abcdef"
    instance_type    = "ORGANIZATION"
    owner_account_id = "222222222222"
    mfa_mode         = "ALWAYS_ON"
    observed_at      = "2000-01-01T00:00:00Z"
    evidence_sha256  = "0000000000000000000000000000000000000000000000000000000000000000"
  }
  configuration = {
    identity_center = { instance_arn = "arn:aws:sso:::instance/ssoins-0123456789abcdef", target_account_ids = ["111111111111"], administration_account_id = "222222222222" }
    member_policy   = { account_id = "111111111111" }
  }
}

run "three_roles_with_their_own_policies" {
  command = plan
  assert {
    condition     = length(module.iam_access) == 1 && module.iam_access["candidate"].developer_managed_attachment_quota.remaining_portfolio_slots >= 0 && module.iam_access["candidate"].developer_inline_policy_quota.remaining_bytes > 0
    error_message = "The permission sets exist once and stay inside the limits of the service."
  }
  assert {
    condition     = module.iam_account_policies["candidate"].policy_headroom_characters > 0
    error_message = "The developer policy of the member account stays inside its limit."
  }
}
