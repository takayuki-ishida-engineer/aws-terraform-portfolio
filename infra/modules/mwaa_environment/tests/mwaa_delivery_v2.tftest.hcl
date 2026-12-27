# Synthetic negative inputs only. The actual null gate stays in place for these plans.
mock_provider "aws" {}

variables {
  scope = { project = "fixture", environment = "prod", partition = "aws", account_id = "000000000000", region = "ca-central-1" }
}

run "module_is_closed_by_default" {
  command = plan
  assert {
    condition     = output.delivery_v2_review_status == "HOLD" && length(aws_mwaa_environment.this) == 0 && length(aws_iam_role_policy.delivery_writer) == 0 && length(aws_iam_role_policy.delivery_execution) == 0
    error_message = "No input must leave the environment, publication and permissions closed."
  }
}

run "module_refuses_legacy_plan_in_review" {
  command = plan
  variables {
    delivery_v2 = {
      release_sha256 = sha256("{}")
      release_json   = "{}"
      plan_json      = jsonencode({ schema = "warehouse-dbt-publication-plan-v1" })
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
  expect_failures = [var.delivery_v2]
}
