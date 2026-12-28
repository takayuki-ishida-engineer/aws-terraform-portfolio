# gate operations-reports.tf var.operations_reports_design == null
# Offline plan behind the gate. The repository keeps the gate closed.
mock_provider "aws" {}

variables {
  scope = { project = "project", environment = "prod", partition = "aws", account_id = "000000000000", region = "ca-central-1" }
  operations_reports_design = {
    artifact             = { s3_bucket = "project-prod-s3-artifacts", s3_key = "lambda/operations-reports.zip", s3_object_version = "synthetic-v1" }
    release_index_sha256 = "0000000000000000000000000000000000000000000000000000000000000000"
    keys = {
      operations = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000003"
      logs       = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000001"
      response   = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000004"
    }
    log_group_arns = { api_access = "arn:aws:logs:ca-central-1:000000000000:log-group:/project/prod/api", kubernetes_events = "arn:aws:logs:ca-central-1:000000000000:log-group:/project/prod/kubernetes-events" }
  }
}

run "reports_are_wired_and_switched_off" {
  command = plan
  assert {
    condition     = alltrue([for s in values(output.operations_reports_candidate.schedules) : s == "DISABLED"]) && output.operations_reports_candidate.role_arns["ops-summary"] == "arn:aws:iam::000000000000:role/project-prod-role-sec-ops-summary"
    error_message = "The topic policy names this role, and nothing starts."
  }
}

run "switched_on_with_the_first_change_is_refused" {
  command = plan
  variables {
    operations_reports_design = {
      artifact             = { s3_bucket = "project-prod-s3-artifacts", s3_key = "lambda/operations-reports.zip", s3_object_version = "synthetic-v1" }
      release_index_sha256 = "0000000000000000000000000000000000000000000000000000000000000000"
      keys = {
        operations = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000003"
        logs       = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000001"
        response   = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000004"
      }
      log_group_arns = { api_access = "arn:aws:logs:ca-central-1:000000000000:log-group:/project/prod/api", kubernetes_events = "arn:aws:logs:ca-central-1:000000000000:log-group:/project/prod/kubernetes-events" }
      enabled        = true
    }
  }
  expect_failures = [var.operations_reports_design]
}
