# Offline plan of the account defaults with synthetic values and a mock provider.
mock_provider "aws" {}

variables {
  scope       = { project = "project", environment = "prod", partition = "aws", account_id = "000000000000", region = "ca-central-1" }
  ebs_key_arn = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000000"
}

run "nothing_is_public_or_unencrypted_by_default" {
  command = plan
  assert {
    condition = output.settings == {
      metadata_tokens        = "required"
      metadata_hop_limit     = 1
      ebs_encryption         = true
      ebs_key_arn            = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000000"
      snapshot_sharing       = "block-all-sharing"
      image_sharing          = "block-new-sharing"
      serial_console         = false
      internet_gateway_mode  = "block-ingress"
      s3_public_access_block = true
      document_sharing       = "Disable"
    }
    error_message = "Every account default must stay at its strict value."
  }
}

run "foreign_key_is_refused" {
  command = plan
  variables {
    ebs_key_arn = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000000"
  }
  expect_failures = [var.ebs_key_arn]
}
