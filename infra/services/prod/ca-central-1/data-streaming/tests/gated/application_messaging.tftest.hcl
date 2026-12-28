# gate application-messaging.tf var.application_messaging == null
# Offline plan behind the gate. The repository keeps the gate closed.
mock_provider "aws" {}

variables {
  scope = { project = "project", environment = "prod", partition = "aws", account_id = "000000000000", region = "ca-central-1" }
  application_messaging = {
    purpose             = "orders"
    operations_key_arn  = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000003"
    boundary_arn        = "arn:aws:iam::000000000000:policy/project-prod-policy-boundary-service"
    publisher_role_arns = ["arn:aws:iam::000000000000:role/project-prod-role-sample-api"]
    queues              = { orders = { visibility_seconds = 180, filter = "{\"kind\":[\"created\"]}" } }
    schedules           = { nightly = { expression = "cron(0 3 * * ? *)", queue = "orders" } }
  }
}

run "messages_are_wired_and_quiet" {
  command = plan
  assert {
    condition     = output.application_messaging_candidate.messaging.schedules["nightly"] == "DISABLED" && output.application_messaging_candidate.messaging.redrive["orders"].source_arn == "arn:aws:sqs:ca-central-1:000000000000:project-prod-sqs-orders"
    error_message = "Jobs wait for the activation, and RB-07 knows the queue."
  }
}

run "switched_on_with_the_first_change_is_refused" {
  command = plan
  variables {
    application_messaging = {
      purpose             = "orders"
      operations_key_arn  = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000003"
      boundary_arn        = "arn:aws:iam::000000000000:policy/project-prod-policy-boundary-service"
      publisher_role_arns = ["arn:aws:iam::000000000000:role/project-prod-role-sample-api"]
      queues              = { orders = { visibility_seconds = 180, filter = "{\"kind\":[\"created\"]}" } }
      schedules           = { nightly = { expression = "cron(0 3 * * ? *)", queue = "orders" } }
      enabled             = true
    }
  }
  expect_failures = [var.application_messaging]
}
