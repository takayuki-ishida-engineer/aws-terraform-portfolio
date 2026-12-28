# Pre-implementation native test candidate (not run). Mock providers only.
# All live vendor APIs are outside scope; lack of network attempts is a separate observation.
mock_provider "aws" {}
mock_provider "datadog" {}
mock_provider "newrelic" {}
mock_provider "signalfx" {}
mock_provider "dynatrace" {}
mock_provider "sumologic" {}
mock_provider "splunk" {}
mock_provider "elasticstack" {}
mock_provider "pagerduty" {}
mock_provider "grafana" {}
mock_provider "swo" {}

variables {
  project        = "project"
  aws_account_id = "111111111111"
}

run "inert_by_default" {
  command = plan
  assert {
    condition     = length(output.external_services_candidate) == 0
    error_message = "Nothing may be created while every vendor block is null."
  }
}

run "datadog_refused" {
  command = plan
  variables {
    datadog = {
      datadog_principal_arns = ["arn:aws:iam::111111111111:root"]
      service_name           = "sample-api"
    }
  }
  expect_failures = [var.datadog]
}

run "newrelic_refused" {
  command = plan
  variables {
    endpoints = { newrelic_region = "US" }
    newrelic = {
      account_id     = "1234567"
      principal_arns = ["arn:aws:iam::111111111111:root"]
      metric_stream = {
        include_filters    = { "AWS/Lambda" = ["Errors"] }
        backup_bucket_arn  = "arn:aws:s3:::fixture-backup"
        kms_key_arn        = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-4000-8000-000000000001"
        license_secret_arn = "arn:aws:secretsmanager:ca-central-1:111111111111:secret:fixture"
      }
      app_name = "sample-api"
    }
  }
  expect_failures = [var.newrelic]
}

run "pagerduty_refused" {
  command = plan
  variables {
    pagerduty = {
      escalation = [{ delay_minutes = 30, targets = [{ type = "schedule_reference", id = "PABCDEF" }] }]
    }
  }
  expect_failures = [var.pagerduty]
}

run "plain_http_endpoint_refused" {
  command = plan
  variables {
    endpoints = {
      grafana_url = "http://grafana.example.invalid"
    }
  }
  expect_failures = [var.endpoints]
}

run "no_selection_is_closed" {
  command = plan
  assert {
    condition = (
      output.effective_selection_candidate.activation_permitted == false &&
      contains(output.effective_selection_candidate.blockers, "SELECTION_REQUIRED") &&
      toset(keys(output.effective_selection_candidate.input_status)) == toset([
        "datadog", "newrelic", "splunk_observability", "dynatrace", "sumologic",
        "splunk_platform", "elastic", "pagerduty", "grafana", "solarwinds"
      ]) &&
      toset(keys(output.effective_selection_candidate.provider_isolation)) ==
      toset(keys(output.effective_selection_candidate.input_status)) &&
      alltrue([for state in values(output.effective_selection_candidate.input_status) : state == "SELECTION_REQUIRED"]) &&
      alltrue([for state in values(output.effective_selection_candidate.provider_isolation) :
      state.configuration == "NOT_VERIFIED" && state.authentication == "NOT_VERIFIED" && state.outbound_access == "NOT_VERIFIED"])
    )
    error_message = "All ten vendor states must remain inert without a reviewed scoped reference."
  }
}

run "zero_account_refused" {
  command = plan
  variables {
    aws_account_id = "000000000000"
  }
  expect_failures = [var.aws_account_id]
}

run "orphan_receipt_refused" {
  command = plan
  variables {
    selection_receipt_candidate = {
      edge             = "E097"
      producer_commit  = "0000000000000000000000000000000000000000"
      producer_tree    = "0000000000000000000000000000000000000000"
      selection_sha256 = "0000000000000000000000000000000000000000000000000000000000000000"
      payload_sha256   = "0000000000000000000000000000000000000000000000000000000000000000"
      expires_at       = "2000-01-01T00:00:00Z"
    }
  }
  expect_failures = [output.effective_selection_candidate]
}

run "unselected_receipt_refused" {
  command = plan
  variables {
    security_route_evidence = {
      trial = {
        account_id   = "111111111111"
        region       = "ca-central-1"
        "source"     = "cloudtrail"
        event_family = "root_usage"
        site         = "fixture"
        vendor       = "datadog"
        via          = "security_lake"
        receipt_id   = "fixture-receipt"
        mapping_id   = "fixture-mapping"
        detection_id = "fixture-detection"
      }
    }
  }
  expect_failures = [var.security_route_evidence]
}
