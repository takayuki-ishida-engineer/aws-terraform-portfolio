# gate account-defaults.tf var.account_security_defaults == null
mock_provider "aws" {}

variables {
  scope                     = { project = "project", environment = "prod", partition = "aws", account_id = "000000000000", region = "ca-central-1" }
  account_security_defaults = { ebs_key_arn = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000000", sole_owner = true }
}

run "defaults_are_planned_once" {
  command = plan
  assert {
    condition     = output.account_security_defaults_candidate["this"].metadata_tokens == "required" && output.account_security_defaults_candidate["this"].internet_gateway_mode == "block-ingress"
    error_message = "The root must pass the scope and plan the strict defaults."
  }
}

run "shared_account_is_refused" {
  command = plan
  variables {
    account_security_defaults = { ebs_key_arn = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000000", sole_owner = false }
  }
  expect_failures = [var.account_security_defaults]
}
