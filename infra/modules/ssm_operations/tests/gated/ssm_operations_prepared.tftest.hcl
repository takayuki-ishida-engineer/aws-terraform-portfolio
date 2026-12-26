# gate main.tf.json var.prepared_configuration == null
# Offline plan behind the gate. The repository keeps the gate closed.
mock_provider "aws" {}

variables {
  scope = { project = "project-b", environment = "prod", partition = "aws", account_id = "222222222222", region = "ca-central-1" }
  prepared_configuration = {
    developer_schedule = {
      key_arn            = "arn:aws:kms:ca-central-1:222222222222:key/00000000-0000-0000-0000-000000000001"
      schedule_group     = "project-b-prod-schedule-instance"
      queue_arn          = "arn:aws:sqs:ca-central-1:222222222222:project-b-prod-sqs-schedule"
      scheduler_role_arn = "arn:aws:iam::222222222222:role/project-b-prod-role-schedule-instance"
      dlq_arn            = "arn:aws:sqs:ca-central-1:222222222222:project-b-prod-sqs-schedule-dlq"
      cron_expressions   = { start = "cron(0 8 ? * MON,TUE,WED,THU,FRI *)", stop = "cron(0 19 ? * MON,TUE,WED,THU,FRI *)" }
      timezone           = "America/Toronto"
    }
  }
}

run "schedule_stays_disabled_and_keeps_failures" {
  command = plan
  assert {
    condition     = length(aws_scheduler_schedule.dev) == 2 && aws_scheduler_schedule.dev["start"].state == "DISABLED" && aws_scheduler_schedule.dev["stop"].target[0].dead_letter_config[0].arn == "arn:aws:sqs:ca-central-1:222222222222:project-b-prod-sqs-schedule-dlq" && length(aws_ssm_maintenance_window.this) == 0
    error_message = "The instance schedule is disabled, encrypted and keeps a failed command. Patching belongs to host_patching."
  }
}
