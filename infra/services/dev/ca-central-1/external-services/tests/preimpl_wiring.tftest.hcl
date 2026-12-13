# Pre-implementation native test candidate (not run). Mock providers only; no vendor
# API and no AWS API is contacted.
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
  project = "project"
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
    newrelic = {
      account_id = "1234567"
      app_name   = "sample-api"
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
