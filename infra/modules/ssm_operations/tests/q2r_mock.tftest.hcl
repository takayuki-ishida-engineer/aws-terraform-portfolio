mock_provider "aws" {}

variables {
  scope = {
    project     = "fixture"
    environment = "dev"
    partition   = "aws"
    region      = "ca-central-1"
    account_id  = "000000000000"
  }
}

run "synthetic_contract" {
  command = plan
  variables {
    configuration = { schedule_group = "default", queue_arn = "arn:aws:sqs:ca-central-1:000000000000:fixture", scheduler_role_arn = "arn:aws:iam::000000000000:role/fixture-scheduler", window_name = "fixture-dev-ssm", approved_patch_cron = "cron(0 10 ? * MON *)", duration_hours = 2, cutoff_hours = 1 }
  }
  assert {
    condition = (
      length(aws_scheduler_schedule.dev) == 2 && alltrue([for s in aws_scheduler_schedule.dev : s.state == "DISABLED" && s.schedule_expression_timezone == "America/Toronto"]) &&
      aws_scheduler_schedule.dev["start"].schedule_expression == "cron(0 8 ? * MON-FRI *)" &&
      aws_scheduler_schedule.dev["stop"].schedule_expression == "cron(0 19 ? * MON-FRI *)" &&
      !aws_ssm_maintenance_window.this["candidate"].enabled && !aws_ssm_maintenance_window.this["candidate"].allow_unassociated_targets
    )
    error_message = "Keep the approved Toronto schedules and maintenance window dormant."
  }
}

run "non_synthetic_scope_refused" {
  command = plan
  variables {
    scope = {
      project     = "fixture"
      environment = "dev"
      partition   = "aws"
      region      = "ca-central-1"
      account_id  = "111111111111"
    }
    configuration = { schedule_group = "default", queue_arn = "arn:aws:sqs:ca-central-1:000000000000:fixture", scheduler_role_arn = "arn:aws:iam::000000000000:role/fixture-scheduler", window_name = "fixture-dev-ssm", approved_patch_cron = "cron(0 10 ? * MON *)", duration_hours = 2, cutoff_hours = 1 }
  }
  expect_failures = [var.configuration]
}
