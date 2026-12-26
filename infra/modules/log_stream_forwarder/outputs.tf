output "delivery_stream_arn" {
  description = "Firehose delivery stream ARN."
  value       = aws_kinesis_firehose_delivery_stream.this.arn
}

output "firehose_role_arn" {
  description = "Role Firehose assumes for delivery, backup and secret retrieval."
  value       = aws_iam_role.firehose.arn
}

output "subscription_role_arn" {
  description = "Role CloudWatch Logs assumes for subscription delivery (null without subscriptions)."
  value       = try(aws_iam_role.logs[0].arn, null)
}
