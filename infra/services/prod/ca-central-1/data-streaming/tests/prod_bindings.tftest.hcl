mock_provider "aws" {}
variables {
  scope = {
    project    = "fixture", environment = "prod", partition = "aws",
    account_id = "000000000000", region = "ca-central-1"
  }
}

run "prod_streaming_no_binding" {
  command = plan
  assert {
    condition     = output.streaming_boundary_reference_candidate == null
    error_message = "No broker or location may be published from absent evidence."
  }
}
