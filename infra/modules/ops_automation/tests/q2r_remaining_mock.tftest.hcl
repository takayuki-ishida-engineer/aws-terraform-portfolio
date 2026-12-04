mock_provider "aws" {}

variables {
  scope = { project = "fixture", environment = "dev", partition = "aws", region = "ca-central-1", account_id = "000000000000" }
}

run "disabled_inventory" {
  command = plan
  assert {
    condition     = length(aws_appconfig_application.this) == 0 && length(aws_sfn_state_machine.this) == 0
    error_message = "Unexpected draft resource inventory or contract."
  }
}
