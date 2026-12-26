# Offline plan of the reports with synthetic values and a mock provider.
mock_provider "aws" {}

variables {
  scope                = { project = "project", environment = "prod", partition = "aws", account_id = "000000000000", region = "ca-central-1" }
  artifact             = { s3_bucket = "project-prod-s3-artifacts", s3_key = "operations-reports.zip", s3_object_version = "v1" }
  release_index_sha256 = "0000000000000000000000000000000000000000000000000000000000000000"
  keys = {
    operations = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000003"
    logs       = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000001"
    response   = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000004"
  }
  log_group_arns    = { api_access = "arn:aws:logs:ca-central-1:000000000000:log-group:/project/prod/api", kubernetes_events = "arn:aws:logs:ca-central-1:000000000000:log-group:/project/prod/kubernetes-events" }
  event_bus_name    = "project-prod-eventbus-ops"
  topic_arn         = "arn:aws:sns:ca-central-1:000000000000:project-prod-sns-operations"
  failure_queue_arn = "arn:aws:sqs:ca-central-1:000000000000:project-prod-sqs-ops-failed-starts"
}

run "quiet_by_default_and_one_start_per_job" {
  command = plan
  assert {
    condition     = join(",", keys(output.reports.schedules)) == "api-errors,container-failures,report-daily,report-weekly" && alltrue([for s in values(output.reports.schedules) : s == "DISABLED"])
    error_message = "Every reviewed query and both reports have one schedule, and none runs before the activation."
  }
  assert {
    condition     = aws_cloudwatch_event_rule.schedule["container-failures"].schedule_expression == "cron(5/15 * * * ? *)"
    error_message = "The start follows the end of the window."
  }
}

run "functions_change_nothing" {
  command = plan
  assert {
    condition = length(flatten([for p in values(output.reports.policies) : [for s in jsondecode(p.policy).Statement : [for a in s.Action : a
    if !contains(["dynamodb:GetItem", "dynamodb:PutItem", "dynamodb:Scan", "events:PutEvents", "kms:Decrypt", "kms:GenerateDataKey", "logs:DescribeLogGroups", "logs:FilterLogEvents", "logs:GetQueryResults", "logs:StartQuery", "logs:StopQuery", "sns:Publish", "sqs:SendMessage"], a)]]])) == 0
    error_message = "The reports read, record and tell. They hold no right on a workload."
  }
  assert {
    condition     = strcontains(aws_cloudwatch_event_rule.image.event_pattern, "aws.inspector2") && aws_lambda_function_event_invoke_config.image.maximum_retry_attempts == 2
    error_message = "An Inspector event is tried again and then kept."
  }
}

run "log_group_wildcard_is_refused" {
  command = plan
  variables {
    log_group_arns = { api_access = "arn:aws:logs:ca-central-1:000000000000:log-group:*", kubernetes_events = "arn:aws:logs:ca-central-1:000000000000:log-group:/project/prod/kubernetes-events" }
  }
  expect_failures = [var.log_group_arns]
}
