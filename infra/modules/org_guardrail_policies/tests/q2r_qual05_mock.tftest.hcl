mock_provider "aws" {}

variables {
  scope = { project = "fixture", environment = "dev", partition = "aws", region = "ca-central-1", account_id = "000000000000" }
}

run "synthetic_detached_deny_policy" {
  command = plan
  variables {
    configuration = {
      deny_policy_documents = {
        fixture-dev-scp-guardrail = jsonencode({
          Version   = "2012-10-17"
          Statement = [{ Effect = "Deny", Action = "organizations:LeaveOrganization", Resource = "*" }]
        })
      }
    }
  }
  assert {
    condition = (
      length(aws_organizations_policy.guardrail) == 1 &&
      aws_organizations_policy.guardrail["fixture-dev-scp-guardrail"].type == "SERVICE_CONTROL_POLICY" &&
      jsondecode(aws_organizations_policy.guardrail["fixture-dev-scp-guardrail"].content).Statement[0].Effect == "Deny"
    )
    error_message = "Only the synthetic detached deny policy may be selected."
  }
}

run "reject_allow_document" {
  command = plan
  variables {
    configuration = {
      deny_policy_documents = {
        fixture-dev-scp-guardrail = jsonencode({
          Version   = "2012-10-17"
          Statement = [{ Effect = "Allow", Action = "organizations:LeaveOrganization", Resource = "*" }]
        })
      }
    }
  }
  expect_failures = [var.configuration]
}
