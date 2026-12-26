# Pre-implementation native test candidate (not run). Mock provider only.
mock_provider "aws" {}

variables {
  expected_scope = {
    project = "test", environment = "dev", partition = "aws", region = "ca-central-1", account_id = "000000000000"
  }
  name_prefix      = "test-dev"
  cluster_name     = "test-dev-eks"
  workspace_arn    = "arn:aws:aps:ca-central-1:000000000000:workspace/ws-00000000-0000-0000-0000-000000000000"
  service_accounts = { prometheus = { namespace = "monitoring", name = "kube-prometheus-stack-prometheus" } }
}

run "remote_write_only" {
  command = plan

  assert {
    condition     = jsondecode(aws_iam_role_policy.ingest.policy).Statement[0].Action == ["aps:RemoteWrite"] && jsondecode(aws_iam_role_policy.ingest.policy).Statement[0].Resource == var.workspace_arn
    error_message = "Ingest policy must allow only aps:RemoteWrite on the given workspace."
  }
  assert {
    condition     = output.remote_write_url == "https://aps-workspaces.ca-central-1.amazonaws.com/workspaces/ws-00000000-0000-0000-0000-000000000000/api/v1/remote_write"
    error_message = "remote_write_url must follow the documented endpoint form."
  }
  assert {
    condition     = aws_eks_pod_identity_association.ingest["prometheus"].namespace == "monitoring"
    error_message = "Pod Identity association must bind the listed service account."
  }
}

run "rejects_non_amp_arn" {
  command = plan
  variables {
    workspace_arn = "arn:aws:s3:::bucket"
  }
  expect_failures = [var.workspace_arn]
}

run "rejects_empty_service_accounts" {
  command = plan
  variables {
    service_accounts = {}
  }
  expect_failures = [var.service_accounts]
}
