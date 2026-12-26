# Offline plan of the log signals with synthetic values and a mock provider.
mock_provider "aws" {}

variables {
  scope                         = { project = "project", environment = "prod", partition = "aws", account_id = "000000000000", region = "ca-central-1" }
  trail_log_group_name          = "/project/prod/trail/management"
  query_log_group_name          = "/project/prod/r53/queries"
  firewall_alert_log_group_name = "/project/prod/nfw/alert"
  web_acls                      = { api = { name = "project-prod-waf-api" }, login = { name = "project-prod-waf-login" } }
}

run "every_signal_has_an_alarm" {
  command = plan
  assert {
    condition     = length(output.alarm_names) == 7 && alltrue([for n in output.alarm_names : startswith(n, "project-prod-alarm-sec-")])
    error_message = "Every filter needs an alarm with the prefix that the event rule selects."
  }
  assert {
    condition     = strcontains(aws_cloudwatch_log_metric_filter.this["framework-name"].pattern, "artx") && strcontains(aws_cloudwatch_log_metric_filter.this["framework-name"].pattern, "ARTeX") && aws_cloudwatch_metric_alarm.logs["framework-name"].threshold == 0
    error_message = "One match of a documented name must reach a person."
  }
  assert {
    condition     = length(output.query_names) == 6 && strcontains(aws_cloudwatch_query_definition.this["framework-names"].query_string, "(artex|artx)")
    error_message = "The investigation queries must use the same name list."
  }
}

run "other_environment_is_refused" {
  command = plan
  variables {
    trail_log_group_name = "/project/dev/trail/management"
  }
  expect_failures = [var.trail_log_group_name]
}

run "viewer_acl_is_refused_here" {
  command = plan
  variables {
    web_acls = { viewer = { name = "project-prod-waf-viewer" } }
  }
  expect_failures = [var.web_acls]
}
