mock_provider "aws" {}

variables {
  scope = {
    project     = "project"
    environment = "prod"
    partition   = "aws"
    account_id  = "000000000000"
    region      = "ca-central-1"
  }
}

run "canonical_local_draft_scope" {
  command = plan

  assert {
    condition = (
      output.candidate_scope == var.scope &&
      output.candidate_scope.account_id == "000000000000" &&
      output.candidate_state_key == "project/prod/ca-central-1/network-protection/terraform.tfstate"
    )
    error_message = "A Root must retain the exact synthetic scope and canonical isolated state key."
  }
}

run "wrong_environment_refused" {
  command = plan

  variables {
    scope = {
      project     = "project"
      environment = "dev"
      partition   = "aws"
      account_id  = "000000000000"
      region      = "ca-central-1"
    }
  }

  expect_failures = [var.scope]
}
