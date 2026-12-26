# gate detection.tf var.detection_design == null
# Offline plan behind the gate. The repository keeps the gate closed.
mock_provider "aws" {}

variables {
  scope = { project = "project", environment = "prod", partition = "aws", account_id = "000000000000", region = "ca-central-1" }
  detection_design = {
    detector_id           = "00000000000000000000000000000000"
    logs_key_arn          = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000001"
    sensitive_bucket_arns = ["arn:aws:s3:::project-prod-s3-app-data", "arn:aws:s3:::project-prod-s3-evidence"]
    boundary_arn          = "arn:aws:iam::000000000000:policy/project-prod-policy-boundary-service"
    web_acls              = { api = { name = "project-prod-waf-api" }, login = { name = "project-prod-waf-login" } }
    lake                  = { kms_key_arn = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000004" }
  }
}

run "sources_are_wired_and_silent" {
  command = plan
  assert {
    condition     = output.detection_candidate.data_trail_arn == "arn:aws:cloudtrail:ca-central-1:000000000000:trail/project-prod-trail-data" && !output.detection_candidate.data_trail_logging
    error_message = "The second trail must exist without logging."
  }
  assert {
    condition     = output.detection_candidate.guardduty_features.RUNTIME_MONITORING == "ENABLED" && output.detection_candidate.guardduty_features.AI_PROTECTION == "DISABLED"
    error_message = "All protection plans except the unused AI services are configured."
  }
  assert {
    condition     = length(output.detection_candidate.alarm_names) == 7 && length(output.detection_candidate.lake.sources) == 5 && one(output.detection_candidate.coverage_limits) == "LAKE_WITHOUT_MANAGEMENT_EVENTS"
    error_message = "Signals and lake are wired, and the missing organization trail stays visible."
  }
}

run "logging_cannot_start_here" {
  command = plan
  variables {
    detection_design = {
      detector_id           = "00000000000000000000000000000000"
      logs_key_arn          = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000001"
      sensitive_bucket_arns = ["arn:aws:s3:::project-prod-s3-app-data"]
      boundary_arn          = "arn:aws:iam::000000000000:policy/project-prod-policy-boundary-service"
      data_logging_enabled  = true
    }
  }
  expect_failures = [var.detection_design]
}
