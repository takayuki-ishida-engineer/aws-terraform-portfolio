# Synthetic negative inputs only. The actual null gate stays in place for these plans.
mock_provider "aws" {}

variables {
  scope = { project = "fixture", environment = "prod", partition = "aws", account_id = "000000000000", region = "ca-central-1" }
}

run "root_is_closed_by_default" {
  command = plan
  assert {
    condition     = output.mwaa_v2_review_status == "HOLD" && output.candidate_mwaa_delivery.activation == "BLOCKED" && output.candidate_mwaa_delivery.status == "INPUT_REQUIRED"
    error_message = "No input must leave the environment, publication and permissions closed."
  }
}

run "root_refuses_self_pinned_incomplete_review" {
  command = plan
  variables {
    mwaa_delivery_v2 = {
      release_sha256 = sha256("{}")
      release_json   = "{}"
      plan_json      = jsonencode({ schema = "warehouse-dbt-publication-plan-v2" })
      owner_json     = "{}"
      seal_json      = "{}"
      seal_sha256    = sha256("{}")
      generation     = 7
      runtime = {
        environment_name    = "fixture"
        build               = "fixture-only"
        airflow             = "3.3.1"
        python              = "3.12"
        constraints_sha256  = sha256("constraints fixture")
        providers_sha256    = sha256("providers fixture")
        requirements_sha256 = sha256("requirements fixture")
        lock_sha256         = sha256("lock fixture")
        b01_receipt_sha256  = sha256("no external receipt")
      }
    }
  }
  expect_failures = [var.mwaa_delivery_v2]
}
