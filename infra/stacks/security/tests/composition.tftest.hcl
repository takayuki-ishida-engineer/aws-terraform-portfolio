mock_provider "aws" {}

variables {
  scope = { project = "fixture", environment = "dev", partition = "aws", region = "ca-central-1", account_id = "000000000000" }
}

run "composition_inventory" {
  command = plan
  assert {
    condition     = toset(keys(output.candidate_resources)) == toset(["audit_logging", "threat_detection", "security_lake", "private_ca", "certificate_automation"])
    error_message = "Unexpected draft resource inventory or contract."
  }
}

run "operational_configuration_closed" {
  command = plan
  variables {
    configuration = {}
  }
  expect_failures = [var.configuration]
}
