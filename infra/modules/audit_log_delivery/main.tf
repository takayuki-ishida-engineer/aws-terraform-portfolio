# Second copy of the management events in CloudWatch Logs. The locked copy in the audit
# bucket is the record; this copy answers name searches and feeds the metric filters
# within minutes. The audit_logging module takes both outputs for its trail.
#
# Evidence: CloudTrail User Guide "Sending events to CloudWatch Logs" (role policy limited
# to the log streams of this account and Region).

locals {
  prefix   = "${var.scope.project}-${var.scope.environment}"
  trail    = "arn:aws:cloudtrail:${var.scope.region}:${var.scope.account_id}:trail/${local.prefix}-audit-trail"
  log_name = "/${var.scope.project}/${var.scope.environment}/trail/management"
}

module "events" {
  source = "../cloudwatch_logs"

  name              = local.log_name
  service           = "trail"
  retention_in_days = var.retention_in_days
  kms_key_arn       = var.kms_key_arn
}

resource "aws_iam_role" "delivery" {
  name                 = "${local.prefix}-role-sec-trail-logs"
  permissions_boundary = var.permissions_boundary_arn
  max_session_duration = 3600
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect    = "Allow"
      Action    = "sts:AssumeRole"
      Principal = { Service = "cloudtrail.amazonaws.com" }
      Condition = { StringEquals = { "aws:SourceAccount" = var.scope.account_id, "aws:SourceArn" = local.trail } }
    }]
  })
  tags = { Name = "${local.prefix}-role-sec-trail-logs", service = "role" }
}

resource "aws_iam_role_policy" "delivery" {
  name = "${local.prefix}-policy-sec-trail-logs"
  role = aws_iam_role.delivery.id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect   = "Allow"
      Action   = ["logs:CreateLogStream", "logs:PutLogEvents"]
      Resource = "arn:aws:logs:${var.scope.region}:${var.scope.account_id}:log-group:${local.log_name}:log-stream:${var.scope.account_id}_CloudTrail_${var.scope.region}*"
    }]
  })
}
