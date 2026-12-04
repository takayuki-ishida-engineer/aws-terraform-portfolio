run "context_valid" {
  command = plan

  variables {
    scope = {
      project     = "project-a"
      environment = "dev"
      partition   = "aws"
      account_id  = "000000000000"
      region      = "ca-central-1"
    }
  }

  assert {
    condition     = output.scope == var.scope
    error_message = "Validated scope must be preserved exactly."
  }

  assert {
    condition     = toset(keys(output.legacy_scope)) == toset(["environment", "partition", "account_id", "region"])
    error_message = "Legacy network scope must not acquire a project field."
  }
}

run "context_invalid_scope" {
  command = plan

  variables {
    scope = {
      project     = "project-a"
      environment = "dev"
      partition   = "aws"
      account_id  = "000000000000"
      region      = "eu-west-1"
    }
  }

  expect_failures = [var.scope]
}
