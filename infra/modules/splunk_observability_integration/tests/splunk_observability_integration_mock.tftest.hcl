# Pre-implementation native test candidate (pass 11, not run). Mock providers only.
mock_provider "aws" {
  mock_data "aws_iam_policy_document" {
    defaults = { json = "{\"Version\":\"2012-10-17\",\"Statement\":[]}" }
  }
}

mock_provider "signalfx" {
  mock_resource "signalfx_aws_external_integration" {
    defaults = {
      id                   = "EXTINT0001"
      external_id          = "abcdefghijklmnop"
      signalfx_aws_account = "arn:aws:iam::333333333333:root"
    }
  }
}

variables {
  project     = "test"
  environment = "dev"
  aws_regions = ["ca-central-1"]
  service     = { name = "test-sample-api" }
}

run "integration_and_detectors" {
  command = plan
  assert {
    condition     = signalfx_aws_integration.this.poll_rate == 300 && signalfx_aws_integration.this.enable_aws_usage == false
    error_message = "Five-minute polling and no usage import by default."
  }
  assert {
    condition     = sort(keys(output.detector_ids)) == tolist(["dbt_failed", "error_pct", "p90_latency", "restarts"])
    error_message = "Four detectors per environment."
  }
}

run "rejects_too_fast_polling" {
  command = plan
  variables {
    poll_rate_seconds = 10
  }
  expect_failures = [var.poll_rate_seconds]
}
