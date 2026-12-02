mock_provider "aws" {}

variables {
  scope = { project = "fixture", environment = "dev", partition = "aws", region = "ca-central-1", account_id = "000000000000" }
}

run "disabled_inventory" {
  command = plan
  assert {
    condition     = length(aws_prometheus_workspace.this) == 0
    error_message = "Unexpected draft resource inventory or contract."
  }
}

run "bounded_synthetic_contract" {
  command = plan
  variables {
    configuration = { alias = "fixture-dev-amp", kms_key_arn = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000000" }
  }
  assert {
    condition     = length(aws_prometheus_workspace.this) == 1 && (aws_prometheus_workspace.this["candidate"].alias == "fixture-dev-amp")
    error_message = "Unexpected draft resource inventory or contract."
  }
}

run "foreign_scope_refused" {
  command = plan
  variables {
    scope         = { project = "fixture", environment = "dev", partition = "aws", region = "ca-central-1", account_id = "111111111111" }
    configuration = { alias = "fixture-dev-amp", kms_key_arn = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000000" }
  }
  expect_failures = [var.configuration]
}
