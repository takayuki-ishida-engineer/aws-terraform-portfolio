output "archive" {
  description = "Stream and source groups. The delivery role is the one writer of the prefix in the storage root."
  value = {
    stream_arn    = local.stream
    role_arn      = "arn:aws:iam::${var.scope.account_id}:role/${local.prefix}-role-logs-raw"
    prefix        = var.archive.prefix
    subscriptions = sort([for s in aws_cloudwatch_log_subscription_filter.this : s.log_group_name])
    record_format = "gzip records of CloudWatch Logs with their envelope"
  }
}
