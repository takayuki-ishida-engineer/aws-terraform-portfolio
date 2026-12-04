mock_provider "aws" {}

variables {
  scope = { project = "fixture", environment = "dev", partition = "aws", region = "ca-central-1", account_id = "000000000000" }
}

run "composition_inventory" {
  command = plan
  assert {
    condition     = toset(keys(output.candidate_resources)) == toset(["redshift_serverless", "glue_catalog", "emr_serverless", "mwaa_environment", "glue_data_quality", "opensearch"])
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
