# Offline plan of the access entries with synthetic values and a mock provider.
mock_provider "aws" {}

variables {
  scope                    = { project = "project", environment = "prod", partition = "aws", account_id = "000000000000", region = "ca-central-1" }
  cluster_name             = "project-prod-eks"
  forbidden_principal_arns = ["arn:aws:iam::000000000000:role/project-prod-role-argocd"]
  entries = {
    mwaa-dbt  = "arn:aws:iam::000000000000:role/project-prod-role-mwaa"
    responder = "arn:aws:iam::000000000000:role/aws-reserved/sso.amazonaws.com/ca-central-1/AWSReservedSSO_Portfolio-Responder_0123456789abcdef"
  }
}

run "groups_only_no_access_policy" {
  command = plan
  assert {
    condition     = output.groups["mwaa-dbt"] == "portfolio:mwaa-dbt" && output.groups["responder"] == "portfolio:incident-responders" && alltrue([for e in aws_eks_access_entry.this : e.type == "STANDARD"])
    error_message = "Rights come from the reviewed Kubernetes roles."
  }
}

run "argocd_role_is_refused" {
  command = plan
  variables {
    entries = { auditor = "arn:aws:iam::000000000000:role/project-prod-role-argocd" }
  }
  expect_failures = [var.entries]
}

run "unknown_purpose_is_refused" {
  command = plan
  variables {
    entries = { admin = "arn:aws:iam::000000000000:role/project-prod-role-admin" }
  }
  expect_failures = [var.entries]
}
