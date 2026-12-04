mock_provider "aws" {}

variables {
  scope = { project = "fixture", environment = "dev", partition = "aws", account_id = "000000000000", region = "ca-central-1" }
}

run "fixed_positive" {
  command = plan
  variables {
    configuration = { application_name = "fixture-dev-policy", workflow_name = "", state_machine_role_arn = "", state_machine_definition = "" }
  }
  assert {
    condition     = aws_appconfig_application.this["candidate"].name == "fixture-dev-policy" && length(aws_sfn_state_machine.this) == 0
    error_message = "The scoped configuration must produce only its approved synthetic plan boundary."
  }
}

run "unqualified_binding_refused" {
  command = plan
  variables {
    configuration = { application_name = "fixture-dev-policy", workflow_name = "", state_machine_role_arn = "", state_machine_definition = "{\"StartAt\":\"Blocked\",\"States\":{\"Blocked\":{\"Type\":\"Fail\"}}}" }
  }
  expect_failures = [var.configuration]
}
