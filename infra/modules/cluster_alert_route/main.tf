# Alerts of the cluster Prometheus on their way to the one intake of all signals:
#
#   Alertmanager -> SNS topic -> SQS queue -> EventBridge Pipe -> operations bus -> intake
#
# The bus gives every alert the same record as an AWS event, so people see one list. The
# queue keeps alerts for four days when the bus does not answer.
#
# Evidence: Prometheus documentation "Alertmanager configuration" (sns_config with SigV4);
# EventBridge User Guide "Amazon SQS as a pipe source", "Pipes permissions".

locals {
  prefix = "${var.scope.project}-${var.scope.environment}"
  base   = "${var.scope.region}:${var.scope.account_id}"
  topic  = "arn:aws:sns:${local.base}:${local.prefix}-sns-cluster-alerts"
  queue  = "arn:aws:sqs:${local.base}:${local.prefix}-sqs-cluster-alerts"
  pipe   = "arn:aws:pipes:${local.base}:pipe/${local.prefix}-pipe-cluster-alerts"
  bus    = "arn:aws:events:${local.base}:event-bus/${var.event_bus_name}"
  sender = "${local.prefix}.prometheus"
  via    = [for s in ["events", "sns", "sqs"] : "${s}.${var.scope.region}.amazonaws.com"]
}

resource "aws_sns_topic" "alerts" {
  name              = "${local.prefix}-sns-cluster-alerts"
  kms_master_key_id = var.operations_key_arn
  tags              = { Name = "${local.prefix}-sns-cluster-alerts", service = "sns" }
}

resource "aws_sqs_queue" "failed" {
  name                              = "${local.prefix}-sqs-cluster-alerts-dlq"
  message_retention_seconds         = 1209600
  kms_master_key_id                 = var.operations_key_arn
  kms_data_key_reuse_period_seconds = 300
  redrive_allow_policy              = jsonencode({ redrivePermission = "byQueue", sourceQueueArns = [local.queue] })
  tags                              = { Name = "${local.prefix}-sqs-cluster-alerts-dlq", service = "sqs" }
}

resource "aws_sqs_queue" "alerts" {
  name                              = "${local.prefix}-sqs-cluster-alerts"
  visibility_timeout_seconds        = 60
  message_retention_seconds         = 345600
  kms_master_key_id                 = var.operations_key_arn
  kms_data_key_reuse_period_seconds = 300
  redrive_policy                    = jsonencode({ deadLetterTargetArn = aws_sqs_queue.failed.arn, maxReceiveCount = 10 })
  tags                              = { Name = "${local.prefix}-sqs-cluster-alerts", service = "sqs" }
}

resource "aws_sqs_queue_policy" "alerts" {
  queue_url = aws_sqs_queue.alerts.id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      { Sid = "EncryptedTransport", Effect = "Deny", Principal = "*", Action = "sqs:*", Resource = local.queue, Condition = { Bool = { "aws:SecureTransport" = "false" } } },
      { Sid = "OwnTopic", Effect = "Allow", Principal = { Service = "sns.amazonaws.com" }, Action = "sqs:SendMessage", Resource = local.queue, Condition = { ArnEquals = { "aws:SourceArn" = local.topic } } },
    ]
  })
}

resource "aws_sns_topic_subscription" "alerts" {
  topic_arn            = aws_sns_topic.alerts.arn
  protocol             = "sqs"
  endpoint             = aws_sqs_queue.alerts.arn
  raw_message_delivery = true
}

# --- Sender: Alertmanager --------------------------------------------------------------------

resource "aws_iam_role" "sender" {
  name                 = "${local.prefix}-role-alertmanager"
  max_session_duration = 3600
  permissions_boundary = var.sender.permissions_boundary_arn
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect    = "Allow"
      Action    = ["sts:AssumeRole", "sts:TagSession"]
      Principal = { Service = "pods.eks.amazonaws.com" }
      Condition = { StringEquals = {
        "aws:SourceAccount"                         = var.scope.account_id
        "aws:RequestTag/eks-cluster-name"           = var.sender.cluster_name
        "aws:RequestTag/kubernetes-namespace"       = var.sender.namespace
        "aws:RequestTag/kubernetes-service-account" = var.sender.service_account
      } }
    }]
  })
  tags = { Name = "${local.prefix}-role-alertmanager", service = "role" }
}

resource "aws_iam_role_policy" "sender" {
  name = "${local.prefix}-policy-alertmanager"
  role = aws_iam_role.sender.id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      { Sid = "OneTopic", Effect = "Allow", Action = ["sns:Publish"], Resource = local.topic },
      { Sid = "TopicKey", Effect = "Allow", Action = ["kms:Decrypt", "kms:GenerateDataKey"], Resource = var.operations_key_arn, Condition = { StringEquals = { "kms:ViaService" = local.via } } },
    ]
  })
}

resource "aws_eks_pod_identity_association" "sender" {
  cluster_name    = var.sender.cluster_name
  namespace       = var.sender.namespace
  service_account = var.sender.service_account
  role_arn        = aws_iam_role.sender.arn
  tags            = { Name = "${local.prefix}-pod-identity-alertmanager", service = "eks" }
  depends_on      = [aws_iam_role_policy.sender]
}

# --- Pipe ------------------------------------------------------------------------------------

resource "aws_iam_role" "pipe" {
  name                 = "${local.prefix}-role-pipe-alerts"
  max_session_duration = 3600
  permissions_boundary = var.service_boundary_arn
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect    = "Allow"
      Action    = "sts:AssumeRole"
      Principal = { Service = "pipes.amazonaws.com" }
      Condition = { StringEquals = { "aws:SourceAccount" = var.scope.account_id }, ArnEquals = { "aws:SourceArn" = local.pipe } }
    }]
  })
  tags = { Name = "${local.prefix}-role-pipe-alerts", service = "role" }
}

resource "aws_iam_role_policy" "pipe" {
  name = "${local.prefix}-policy-pipe-alerts"
  role = aws_iam_role.pipe.id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      { Sid = "ReadQueue", Effect = "Allow", Action = ["sqs:DeleteMessage", "sqs:GetQueueAttributes", "sqs:ReceiveMessage"], Resource = local.queue },
      { Sid = "WriteBus", Effect = "Allow", Action = ["events:PutEvents"], Resource = local.bus },
      { Sid = "Keys", Effect = "Allow", Action = ["kms:Decrypt", "kms:GenerateDataKey"], Resource = var.operations_key_arn, Condition = { StringEquals = { "kms:ViaService" = local.via } } },
    ]
  })
}

resource "aws_pipes_pipe" "alerts" {
  name          = "${local.prefix}-pipe-cluster-alerts"
  description   = "Cluster alerts to the operations bus."
  role_arn      = aws_iam_role.pipe.arn
  source        = aws_sqs_queue.alerts.arn
  target        = local.bus
  desired_state = var.enabled ? "RUNNING" : "STOPPED"
  source_parameters {
    sqs_queue_parameters {
      batch_size = 1
    }
  }
  target_parameters {
    # Names and labels only. The text of an alert can hold data and stays in Alertmanager.
    input_template = "{\"status\": \"<$.body.status>\", \"labels\": <$.body.labels>}"
    eventbridge_event_bus_parameters {
      detail_type = "Cluster Alert"
      source      = local.sender
    }
  }
  tags       = { Name = "${local.prefix}-pipe-cluster-alerts", service = "pipe" }
  depends_on = [aws_iam_role_policy.pipe]
}

resource "aws_cloudwatch_metric_alarm" "stuck" {
  alarm_name          = "${local.prefix}-alarm-cluster-alerts-stuck"
  alarm_description   = "Alerts of the cluster do not reach the operations bus."
  namespace           = "AWS/SQS"
  metric_name         = "ApproximateAgeOfOldestMessage"
  dimensions          = { QueueName = "${local.prefix}-sqs-cluster-alerts" }
  statistic           = "Maximum"
  period              = 60
  evaluation_periods  = 5
  datapoints_to_alarm = 3
  threshold           = 300
  comparison_operator = "GreaterThanThreshold"
  treat_missing_data  = "notBreaching"
  actions_enabled     = var.enabled
  alarm_actions       = [var.topic_arn]
  tags                = { Name = "${local.prefix}-alarm-cluster-alerts-stuck", service = "alarm" }
}
