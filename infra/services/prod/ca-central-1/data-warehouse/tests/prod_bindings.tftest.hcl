mock_provider "aws" {}
variables {
  scope = {
    project    = "fixture", environment = "prod", partition = "aws",
    account_id = "000000000000", region = "ca-central-1"
  }
}

run "prod_search_absent" {
  command = plan
  assert {
    condition     = output.ai_search_reference_candidate == null && length(output.redshift_warehouse_candidate) == 0
    error_message = "M2a must not publish an AI endpoint by default."
  }
}
