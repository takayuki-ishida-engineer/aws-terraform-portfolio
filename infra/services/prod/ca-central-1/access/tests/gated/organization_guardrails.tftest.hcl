# gate permission-ceilings.tf var.organization_guardrails == null
mock_provider "aws" {}

variables {
  scope = { project = "project", environment = "prod", partition = "aws", account_id = "000000000000", region = "ca-central-1" }
  organization_guardrails = {
    administration_account_id = "000000000000"
    organization_id           = "o-exampleorgid"
    exempt_role_arns          = ["arn:aws:iam::*:role/project-prod-role-deploy"]
  }
}

run "policies_exist_without_a_target" {
  command = plan
  assert {
    condition     = length(output.permission_ceilings_candidate.organization["this"].types) == 6 && length(output.permission_ceilings_candidate.organization["this"].attachments) == 0
    error_message = "The baseline is created without any attachment."
  }
}

run "workload_account_is_refused" {
  command = plan
  variables {
    organization_guardrails = {
      administration_account_id = "111111111111"
      organization_id           = "o-exampleorgid"
      exempt_role_arns          = ["arn:aws:iam::*:role/project-prod-role-deploy"]
    }
  }
  expect_failures = [var.organization_guardrails]
}
