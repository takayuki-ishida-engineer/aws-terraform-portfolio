# Offline plan of the alarm groups with synthetic values and a mock provider.
mock_provider "aws" {}

variables {
  scope        = { project = "project", environment = "prod", partition = "aws", account_id = "000000000000", region = "ca-central-1" }
  logs_key_arn = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000001"
  topic_arn    = "arn:aws:sns:ca-central-1:000000000000:project-prod-sns-operations"
  resources = {
    database_cluster                = "project-prod-aurora"
    api_log_group_arn               = "arn:aws:logs:ca-central-1:000000000000:log-group:/project/prod/api"
    kubernetes_events_log_group_arn = "arn:aws:logs:ca-central-1:000000000000:log-group:/project/prod/kubernetes-events"
    kubernetes_events_log_group     = "/project/prod/kubernetes-events"
    api_name                        = "project-prod-api"
  }
}

run "one_signal_per_group" {
  command = plan
  assert {
    condition     = join(",", sort(output.alarms.groups)) == "project-prod-alarm-group-database,project-prod-alarm-group-kubernetes,project-prod-alarm-group-log-anomalies"
    error_message = "A group needs all its resource names."
  }
  assert {
    condition     = join(",", output.alarms.not_created["entrance"]) == "api_stage,backend_load_balancer,backend_target_group"
    error_message = "A group that is not created names what is missing."
  }
  assert {
    condition     = alltrue([for a in aws_cloudwatch_metric_alarm.fixed : !a.actions_enabled]) && alltrue([for a in aws_cloudwatch_metric_alarm.expected : !a.actions_enabled]) && alltrue([for a in aws_cloudwatch_composite_alarm.group : !a.actions_enabled])
    error_message = "Members tell nobody, and the groups wait for the activation."
  }
  assert {
    condition     = aws_cloudwatch_composite_alarm.group["kubernetes"].alarm_rule == "ALARM(\"project-prod-alarm-member-kubernetes-out-of-memory\") OR ALARM(\"project-prod-alarm-member-kubernetes-warnings\")"
    error_message = "The group covers exactly its members."
  }
}

run "sources_of_a_member" {
  command = plan
  assert {
    condition     = aws_cloudwatch_metric_alarm.fixed["log-anomalies-api"].metric_name == "AnomalyCount" && aws_cloudwatch_metric_alarm.fixed["log-anomalies-api"].dimensions["LogAnomalyDetector"] == "project-prod-anomaly-api"
    error_message = "The alarm watches the detector of the same name."
  }
  assert {
    condition     = aws_cloudwatch_metric_alarm.fixed["kubernetes-warnings"].namespace == "project-prod/log-filters" && aws_cloudwatch_log_metric_filter.this["kubernetes-warnings"].log_group_name == "/project/prod/kubernetes-events"
    error_message = "The alarm watches the metric of its filter."
  }
  assert {
    condition     = one([for q in aws_cloudwatch_metric_alarm.expected["database-connections"].metric_query : q.expression if q.id == "expected"]) == "ANOMALY_DETECTION_BAND(value, 3)"
    error_message = "A band alarm compares with the expected range."
  }
}

run "a_log_that_stops_is_an_alarm" {
  command = plan
  variables {
    resources = { cluster_log_group = "/aws/eks/project-prod-eks/cluster" }
  }
  assert {
    condition     = aws_cloudwatch_metric_alarm.fixed["log-delivery-cluster-silent"].treat_missing_data == "breaching" && aws_cloudwatch_metric_alarm.fixed["log-delivery-cluster-silent"].comparison_operator == "LessThanThreshold"
    error_message = "No record for hours is a failure of the log, not a quiet cluster."
  }
  assert {
    condition     = join(",", sort(output.alarms.groups)) == "project-prod-alarm-group-log-delivery"
    error_message = "The stopped log reaches people as its own group."
  }
}

run "maintenance_silences_actions_only" {
  command = plan
  variables {
    suppressor_alarm_name = "project-prod-alarm-maintenance"
    enabled               = true
  }
  assert {
    condition     = alltrue([for a in aws_cloudwatch_composite_alarm.group : one(a.actions_suppressor).alarm == "project-prod-alarm-maintenance" && a.actions_enabled])
    error_message = "The suppressor belongs to every group."
  }
}

run "unknown_name_is_refused" {
  command = plan
  variables {
    resources = { databse_cluster = "typo" }
  }
  expect_failures = [var.resources]
}

run "group_cannot_silence_itself" {
  command = plan
  variables {
    suppressor_alarm_name = "project-prod-alarm-group-database"
  }
  expect_failures = [var.suppressor_alarm_name]
}
