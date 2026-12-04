mock_provider "aws" {}

variables {
  scope = { project = "fixture", environment = "dev", partition = "aws", region = "ca-central-1", account_id = "000000000000" }
}

run "disabled_inventory" {
  command = plan
  assert {
    condition     = length(aws_glue_catalog_database.this) == 0
    error_message = "Unexpected draft resource inventory or contract."
  }
}

run "bounded_synthetic_contract" {
  command = plan
  variables {
    configuration = { database_name = "fixture_dev_glue", location_uri = "s3://fixture-warehouse/prefix/" }
  }
  assert {
    condition     = length(aws_glue_catalog_database.this) == 1 && (aws_glue_catalog_database.this["candidate"].catalog_id == "000000000000")
    error_message = "Unexpected draft resource inventory or contract."
  }
}

run "foreign_scope_refused" {
  command = plan
  variables {
    scope         = { project = "fixture", environment = "dev", partition = "aws", region = "ca-central-1", account_id = "111111111111" }
    configuration = { database_name = "fixture_dev_glue", location_uri = "s3://fixture-warehouse/prefix/" }
  }
  expect_failures = [var.configuration]
}
