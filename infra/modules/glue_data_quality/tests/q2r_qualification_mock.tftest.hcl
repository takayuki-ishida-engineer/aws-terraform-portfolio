mock_provider "aws" {}

variables {
  scope = { project = "fixture", environment = "dev", partition = "aws", account_id = "000000000000", region = "ca-central-1" }
}

run "fixed_positive" {
  command = plan
  variables {
    configuration = { name = "fixture-dev-quality", ruleset = "Rules = [RowCount > 0]", database_name = "fixture_db", table_name = "fixture_table" }
  }
  assert {
    condition     = aws_glue_data_quality_ruleset.this["candidate"].target_table[0].catalog_id == "000000000000" && aws_glue_data_quality_ruleset.this["candidate"].ruleset == var.configuration.ruleset
    error_message = "The scoped configuration must produce only its approved synthetic plan boundary."
  }
}

run "unqualified_binding_refused" {
  command = plan
  variables {
    configuration = { name = "fixture-dev-quality", ruleset = "Rules = [RowCount > 0]", database_name = "fixture_db", table_name = "external" }
  }
  expect_failures = [var.configuration]
}
