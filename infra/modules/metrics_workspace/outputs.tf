output "metrics" {
  description = "References for the identities of Prometheus and Grafana and for the trace collector."
  value = {
    workspace_arn        = var.workspace == null ? null : aws_prometheus_workspace.this["this"].arn
    prometheus_endpoint  = var.workspace == null ? null : aws_prometheus_workspace.this["this"].prometheus_endpoint
    trace_collector_role = var.trace_collector == null ? null : "arn:aws:iam::${var.scope.account_id}:role/${local.prefix}-role-adot-collector"
  }
}
