# Queues and topics. A message that cannot be processed stays 14 days in a dead letter
# queue. Sending it back is safe, because every step is idempotent: an old approval is
# expired by then, and the decision side looks at the facts again.

locals {
  queues = {
    # An event waits up to four days, for example while the function is switched off.
    intake = { name = "response", retention = 345600, visibility = 360, dead_letter = "intake-dlq", tries = 5 }
    # An operation is worthless after its approval. 900 seconds are the longest approval.
    actions     = { name = "response-actions", retention = 900, visibility = 300, dead_letter = "actions-dlq", tries = 2 }
    intake-dlq  = { name = "response-dlq", retention = 1209600, visibility = 60, dead_letter = null, tries = 0 }
    actions-dlq = { name = "response-actions-dlq", retention = 1209600, visibility = 60, dead_letter = null, tries = 0 }
    # Events that EventBridge could not deliver to the intake queue or to the topic.
    rules-dlq = { name = "response-rules-dlq", retention = 1209600, visibility = 60, dead_letter = null, tries = 0 }
  }
  # people      every signal that a rule marks, every decision, every result
  # escalation  late answers, failed operations, a silent intake. Another group of recipients.
  topics    = { people = "security", escalation = "security-escalation" }
  rule_arns = "arn:aws:events:${local.region}:${local.account}:rule/${local.prefix}-rule-sec-*"
}

resource "aws_sqs_queue" "this" {
  for_each                          = local.queues
  name                              = "${local.prefix}-sqs-${each.value.name}"
  message_retention_seconds         = each.value.retention
  visibility_timeout_seconds        = each.value.visibility
  receive_wait_time_seconds         = 20
  kms_master_key_id                 = var.keys.operations
  kms_data_key_reuse_period_seconds = 300
  tags                              = { Name = "${local.prefix}-sqs-${each.value.name}", service = "sqs" }
}

resource "aws_sqs_queue_redrive_policy" "this" {
  for_each  = { for k, q in local.queues : k => q if q.dead_letter != null }
  queue_url = aws_sqs_queue.this[each.key].id
  redrive_policy = jsonencode({
    deadLetterTargetArn = local.queue_arns[each.value.dead_letter]
    maxReceiveCount     = each.value.tries
  })
}

resource "aws_sqs_queue_redrive_allow_policy" "this" {
  for_each  = { for k, q in local.queues : q.dead_letter => k if q.dead_letter != null }
  queue_url = aws_sqs_queue.this[each.key].id
  redrive_allow_policy = jsonencode({
    redrivePermission = "byQueue"
    sourceQueueArns   = [local.queue_arns[each.value]]
  })
}

resource "aws_sqs_queue_policy" "this" {
  for_each  = aws_sqs_queue.this
  queue_url = each.value.id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = concat([
      {
        Sid       = "EncryptedTransport"
        Effect    = "Deny"
        Principal = "*"
        Action    = "sqs:*"
        Resource  = local.queue_arns[each.key]
        Condition = { Bool = { "aws:SecureTransport" = "false" } }
      },
      ], [for sid in ["SecurityRulesOnly"] : {
        Sid       = sid
        Effect    = "Allow"
        Principal = { Service = "events.amazonaws.com" }
        Action    = "sqs:SendMessage"
        Resource  = local.queue_arns[each.key]
        Condition = { ArnLike = { "aws:SourceArn" = local.rule_arns }, StringEquals = { "aws:SourceAccount" = local.account } }
    } if contains(["intake", "rules-dlq"], each.key)])
  })
}

resource "aws_sns_topic" "this" {
  for_each          = local.topics
  name              = "${local.prefix}-sns-${each.value}"
  kms_master_key_id = var.keys.operations
  tags              = { Name = "${local.prefix}-sns-${each.value}", service = "sns" }
}

resource "aws_sns_topic_policy" "this" {
  for_each = aws_sns_topic.this
  arn      = each.value.arn
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Sid       = "SecurityRules"
        Effect    = "Allow"
        Principal = { Service = "events.amazonaws.com" }
        Action    = "sns:Publish"
        Resource  = local.topic_arns[each.key]
        Condition = { ArnLike = { "aws:SourceArn" = local.rule_arns } }
      },
      {
        Sid       = "AlarmsOfThisAccount"
        Effect    = "Allow"
        Principal = { Service = "cloudwatch.amazonaws.com" }
        Action    = "sns:Publish"
        Resource  = local.topic_arns[each.key]
        Condition = { ArnLike = { "aws:SourceArn" = "arn:aws:cloudwatch:${local.region}:${local.account}:alarm:${local.prefix}-*" }, StringEquals = { "aws:SourceAccount" = local.account } }
      },
      {
        Sid       = "ResponseFunctions"
        Effect    = "Allow"
        Principal = { AWS = "arn:aws:iam::${local.account}:root" }
        Action    = "sns:Publish"
        Resource  = local.topic_arns[each.key]
        Condition = { ArnEquals = { "aws:PrincipalArn" = [for name in values(local.role_names) : "arn:aws:iam::${local.account}:role/${name}"] } }
      },
    ]
  })
}

# Recipients are external inputs. An e-mail address confirms its subscription by hand.
resource "aws_sns_topic_subscription" "this" {
  for_each  = var.recipients
  topic_arn = aws_sns_topic.this[each.value.topic].arn
  protocol  = each.value.protocol
  endpoint  = each.value.endpoint
}
