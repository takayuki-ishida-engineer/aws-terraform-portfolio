# Offline plan of the alert route with synthetic values and a mock provider.
mock_provider "aws" {}

variables {
  scope                = { project = "project", environment = "prod", partition = "aws", account_id = "000000000000", region = "ca-central-1" }
  operations_key_arn   = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000003"
  sender               = { cluster_name = "project-prod-eks", namespace = "project-observability", service_account = "project-alertmanager", permissions_boundary_arn = "arn:aws:iam::000000000000:policy/project-prod-policy-boundary-workload" }
  service_boundary_arn = "arn:aws:iam::000000000000:policy/project-prod-policy-boundary-service"
  event_bus_name       = "project-prod-eventbus-ops"
  topic_arn            = "arn:aws:sns:ca-central-1:000000000000:project-prod-sns-operations"
}

run "alerts_keep_names_and_labels_only" {
  command = plan
  assert {
    condition     = output.route.state == "STOPPED" && one(one(aws_pipes_pipe.alerts.target_parameters).eventbridge_event_bus_parameters).source == "project-prod.prometheus"
    error_message = "The pipe waits for the activation and names its source."
  }
  assert {
    condition     = !strcontains(one(aws_pipes_pipe.alerts.target_parameters).input_template, "annotations")
    error_message = "The text of an alert stays in Alertmanager."
  }
  assert {
    condition     = jsondecode(aws_iam_role_policy.sender.policy).Statement[0].Resource == "arn:aws:sns:ca-central-1:000000000000:project-prod-sns-cluster-alerts"
    error_message = "Alertmanager writes to one topic."
  }
}

run "default_service_account_is_refused" {
  command = plan
  variables {
    sender = { cluster_name = "project-prod-eks", namespace = "project-observability", service_account = "default", permissions_boundary_arn = "arn:aws:iam::000000000000:policy/project-prod-policy-boundary-workload" }
  }
  expect_failures = [var.sender]
}
