locals {
  queue_arn_prefix = "arn:aws:sqs:${var.scope.region}:${var.scope.account_id}:"
  queue_url_prefix = "https://sqs.${var.scope.region}.amazonaws.com/${var.scope.account_id}/"

  # Accept only exact regional SQS identifiers. Never return an arbitrary endpoint.
  queue_names = {
    for key, notification in aws_securitylake_subscriber_notification.this : key => (
      try(startswith(notification.subscriber_endpoint, local.queue_arn_prefix), false) ?
      trimprefix(notification.subscriber_endpoint, local.queue_arn_prefix) :
      (try(startswith(notification.subscriber_endpoint, local.queue_url_prefix), false) ?
        trimprefix(notification.subscriber_endpoint, local.queue_url_prefix) : null)
    )
  }
  queues = {
    for key, name in local.queue_names : key => {
      sqs_arn = "${local.queue_arn_prefix}${name}"
      sqs_url = "${local.queue_url_prefix}${name}"
    } if can(regex("^[A-Za-z0-9_-]{1,80}$|^[A-Za-z0-9_-]{1,75}[.]fifo$", name))
  }
}

output "subscriber_candidate" {
  description = "Scoped subscriber metadata and SQS identifiers only. Delivery and readiness remain unverified."
  value = {
    for key, queue in local.queues : key => {
      vendor                = var.configuration.vendor
      data_lake_arn         = var.configuration.data_lake_arn
      subscriber_id         = aws_securitylake_subscriber.this[key].id
      subscriber_arn        = aws_securitylake_subscriber.this[key].arn
      role_arn              = aws_securitylake_subscriber.this[key].role_arn
      s3_bucket_arn         = aws_securitylake_subscriber.this[key].s3_bucket_arn
      source_names          = sort(tolist(var.configuration.source_names))
      source_version        = "2.0"
      notification_mode     = "SQS"
      subscriber_status     = aws_securitylake_subscriber.this[key].subscriber_status
      notification_endpoint = queue
    }
  }
  depends_on = [aws_securitylake_subscriber_notification.this]
  precondition {
    condition = (
      toset(keys(local.queues)) == toset(keys(aws_securitylake_subscriber.this)) &&
      toset(keys(aws_securitylake_subscriber_notification.this)) == toset(keys(aws_securitylake_subscriber.this))
    )
    error_message = "Security Lake must return a non-secret SQS ARN or URL in the approved account and region."
  }
}
