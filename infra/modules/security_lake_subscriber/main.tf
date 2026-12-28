resource "aws_securitylake_subscriber" "this" {
  for_each = var.configuration == null ? {} : { candidate = var.configuration }

  region                 = var.scope.region
  subscriber_name        = "${var.scope.project}-${var.scope.environment}-${each.value.vendor == "elastic_security" ? "elastic" : "splunk"}"
  subscriber_description = "Security Lake S3 access for ${each.value.vendor} in ${var.scope.environment}"
  access_type            = "S3"

  dynamic "source" {
    for_each = sort(tolist(each.value.source_names))
    content {
      aws_log_source_resource {
        source_name    = source.value
        source_version = "2.0"
      }
    }
  }

  subscriber_identity {
    principal   = each.value.subscriber_account_id
    external_id = each.value.external_id
  }

  tags = {
    project = var.scope.project
    env     = var.scope.environment
    service = "security-lake-subscriber"
  }

  lifecycle {
    prevent_destroy = true
  }
}

resource "aws_securitylake_subscriber_notification" "this" {
  for_each = aws_securitylake_subscriber.this

  region        = var.scope.region
  subscriber_id = each.value.id
  configuration {
    sqs_notification_configuration {}
  }

  lifecycle {
    prevent_destroy = true
  }
}
