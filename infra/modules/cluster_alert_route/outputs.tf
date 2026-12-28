output "route" {
  description = "Topic for the Alertmanager values and the state of the pipe."
  value = {
    topic_arn = local.topic
    region    = var.scope.region
    role_arn  = "arn:aws:iam::${var.scope.account_id}:role/${local.prefix}-role-alertmanager"
    state     = aws_pipes_pipe.alerts.desired_state
  }
}
