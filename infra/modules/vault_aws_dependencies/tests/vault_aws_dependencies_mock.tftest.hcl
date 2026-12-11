# Pre-implementation native test candidate (not run). Mock provider only.
mock_provider "aws" {
  override_data {
    target = data.aws_iam_policy_document.key
    values = { json = "{\"Version\":\"2012-10-17\",\"Statement\":[]}" }
  }
}

override_resource {
  target          = aws_kms_key.unseal
  override_during = plan
  values = {
    arn    = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000000"
    key_id = "00000000-0000-0000-0000-000000000000"
  }
}

variables {
  name_prefix    = "test-dev"
  expected_scope = { account_id = "000000000000", region = "ca-central-1" }
  cluster_name   = "test-dev-eks"
}

run "seal_key_and_identity" {
  command = plan

  assert {
    condition     = aws_kms_key.unseal.enable_key_rotation == true && aws_kms_alias.unseal.name == "alias/test-dev-kms-vault-unseal"
    error_message = "Unseal key must rotate and use the documented alias."
  }
  assert {
    condition     = toset(jsondecode(aws_iam_role_policy.server.policy).Statement[0].Action) == toset(["kms:Encrypt", "kms:Decrypt", "kms:DescribeKey"])
    error_message = "Vault server role must hold only the awskms seal permissions."
  }
  assert {
    condition     = aws_eks_pod_identity_association.server.namespace == "vault" && aws_eks_pod_identity_association.server.service_account == "vault"
    error_message = "Pod Identity must bind vault/vault by default."
  }
}

run "rejects_short_deletion_window" {
  command = plan
  variables {
    key_deletion_window_days = 3
  }
  expect_failures = [var.key_deletion_window_days]
}
