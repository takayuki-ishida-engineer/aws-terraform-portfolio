output "metric_stream_arn" {
  value = aws_cloudwatch_metric_stream.this.arn
}

output "delivery_stream_arn" {
  value = module.delivery.delivery_stream_arn
}

output "metric_stream_role_arn" {
  value = aws_iam_role.metric_stream.arn
}

output "firehose_role_arn" {
  value = module.delivery.firehose_role_arn
}

output "metric_namespaces" {
  value = sort(keys(var.include_filters))
}

output "newrelic_region" {
  value = var.newrelic_region
}
