# Offline plan of the optional warehouse access of Grafana.
mock_provider "aws" {}

variables {
  expected_scope  = { project = "project", environment = "prod", partition = "aws", region = "ca-central-1", account_id = "000000000000" }
  cluster_name    = "project-prod-eks"
  workspace_arn   = "arn:aws:aps:ca-central-1:000000000000:workspace/ws-00000000-0000-0000-0000-000000000000"
  namespace       = "monitoring"
  service_account = "project-grafana"
}

run "nothing_without_a_source" {
  command = plan
  assert {
    condition     = length(aws_iam_role_policy.redshift) == 0
    error_message = "The warehouse is optional."
  }
}

run "one_workgroup_and_own_statements" {
  command = plan
  variables {
    redshift_source = { workgroup_arn = "arn:aws:redshift-serverless:ca-central-1:000000000000:workgroup/00000000-0000-0000-0000-000000000000" }
  }
  assert {
    condition     = strcontains(aws_iam_role_policy.redshift["this"].policy, "redshift-data:statement-owner-iam-userid") && !strcontains(aws_iam_role_policy.redshift["this"].policy, "BatchExecuteStatement") && !strcontains(aws_iam_role_policy.redshift["this"].policy, "secretsmanager")
    error_message = "Grafana reads its own results and holds no secret."
  }
}

run "other_account_is_refused" {
  command = plan
  variables {
    redshift_source = { workgroup_arn = "arn:aws:redshift-serverless:ca-central-1:111111111111:workgroup/00000000-0000-0000-0000-000000000000" }
  }
  expect_failures = [var.redshift_source]
}
