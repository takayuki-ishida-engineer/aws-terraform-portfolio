mock_provider "aws" {}
variables {
  scope = {
    project    = "fixture", environment = "prod", partition = "aws",
    account_id = "000000000000", region = "ca-central-1"
  }
}

run "prod_database_target_is_not_activation" {
  command = plan
  assert {
    condition = (
      output.prod_database_operating_target.engine_major == 16 &&
      output.prod_database_operating_target.backup_retention_period == 35 &&
      !output.prod_database_operating_target.activation_permitted &&
      length(output.database_access_candidate) == 0
    )
    error_message = "Operating targets must be reported without creating database access."
  }
}
