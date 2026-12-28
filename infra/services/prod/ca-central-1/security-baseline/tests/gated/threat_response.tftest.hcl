# gate threat-response.tf var.threat_response_design == null
# Offline plan behind the gate. The repository keeps the gate closed.
mock_provider "aws" {}

variables {
  scope = { project = "project", environment = "prod", partition = "aws", account_id = "000000000000", region = "ca-central-1" }
  threat_response_design = {
    artifact          = { s3_bucket = "project-prod-s3-artifacts", s3_key = "lambda/threat-response.zip", s3_object_version = "synthetic-v1" }
    approver_role_ids = ["AROAEXAMPLERESPONDER"]
    limits_version    = "2026-12-25.1"
    keys = {
      operations = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000003"
      evidence   = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000004"
      logs       = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000001"
    }
    targets = {
      vpc_id               = "vpc-0123456789abcdef0"
      boundary_arns        = ["arn:aws:iam::000000000000:policy/project-prod-policy-boundary-workload"]
      protected_role_names = ["project-prod-role-deploy", "project-prod-role-recovery"]
    }
    secret_reader_role_arns = ["arn:aws:iam::000000000000:role/project-prod-role-csi"]
    service_boundary_arn    = "arn:aws:iam::000000000000:policy/project-prod-policy-boundary-service"
  }
}

run "signals_reach_the_response_and_nothing_is_on" {
  command = plan
  assert {
    condition     = !output.threat_response_candidate.response.enabled && alltrue([for s in output.threat_response_candidate.rule_states : s == "DISABLED"]) && length(output.threat_response_candidate.forwarded) == 5
    error_message = "Rules and functions are wired and switched off."
  }
  assert {
    condition     = output.threat_response_candidate.response.evidence_writer_role_arn == "arn:aws:iam::000000000000:role/project-prod-role-sec-contain"
    error_message = "The storage root must name this role as the only evidence writer."
  }
}

run "switching_on_here_is_refused" {
  command = plan
  variables {
    threat_response_design = {
      artifact          = { s3_bucket = "project-prod-s3-artifacts", s3_key = "lambda/threat-response.zip", s3_object_version = "synthetic-v1" }
      approver_role_ids = ["AROAEXAMPLERESPONDER"]
      limits_version    = "2026-12-25.1"
      keys = {
        operations = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000003"
        evidence   = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000004"
        logs       = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000001"
      }
      targets = {
        vpc_id               = "vpc-0123456789abcdef0"
        boundary_arns        = ["arn:aws:iam::000000000000:policy/project-prod-policy-boundary-workload"]
        protected_role_names = ["project-prod-role-deploy", "project-prod-role-recovery"]
      }
      secret_reader_role_arns = ["arn:aws:iam::000000000000:role/project-prod-role-csi"]
      service_boundary_arn    = "arn:aws:iam::000000000000:policy/project-prod-policy-boundary-service"
      enabled                 = true
    }
  }
  expect_failures = [var.threat_response_design]
}
