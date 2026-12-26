# gate main.tf.json var.prepared_configuration == null
# Offline plan behind the gate. The repository keeps the gate closed.
mock_provider "aws" {}

variables {
  scope = { project = "project-b", environment = "prod", partition = "aws", account_id = "222222222222", region = "ca-central-1" }
  prepared_configuration = {
    name           = "project-b-prod-alarm-api-errors"
    namespace      = "AWS/ApiGateway"
    metric_name    = "5XXError"
    dimensions     = { ApiName = "project-b-prod-api" }
    threshold      = 5
    action_arns    = ["arn:aws:sns:ca-central-1:222222222222:project-b-prod-sns-operations"]
    suppressor_arn = "arn:aws:cloudwatch:ca-central-1:222222222222:alarm:project-b-prod-alarm-maintenance"
  }
}

run "signal_stays_silent" {
  command = plan
  assert {
    condition     = aws_cloudwatch_metric_alarm.this["candidate"].actions_enabled == false && aws_cloudwatch_composite_alarm.this["candidate"].actions_enabled == false && aws_cloudwatch_composite_alarm.this["candidate"].actions_suppressor[0].alarm == var.prepared_configuration.suppressor_arn
    error_message = "The prepared signal has its suppressor and sends nothing."
  }
}
