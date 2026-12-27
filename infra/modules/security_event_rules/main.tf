# Rules that bring every security signal to the response intake and, on a second and
# independent path, to people. A signal that needs a person is sent to the topic by the
# rule itself, so a broken intake cannot hide it.
#
# IAM, sign-in and organization events exist only on the bus of us-east-1. Copies of the
# "global" rules there forward them to the default bus of the home Region, where the same
# rules match again. The event keeps its original Region field.
#
# The patterns are plain JSON, so that cicd/contracts/test_security_events.py checks them
# against synthetic events. A rule selects; it never decides about a response.
#
# Evidence: EventBridge User Guide "Event patterns", "Cross-Region event delivery",
# "Management events from AWS services" (read-only events need their own rule state);
# Security Hub User Guide "EventBridge event formats" (two detail types for CSPM and the
# unified service); GuardDuty User Guide "Processing findings with EventBridge".

locals {
  prefix = "${var.scope.project}-${var.scope.environment}"
  home   = "arn:aws:events:${var.scope.region}:${var.scope.account_id}"
  rules = jsondecode(templatefile("${path.module}/patterns/rules.json.tftpl", {
    prefix         = local.prefix
    secret_readers = sort(tolist(var.secret_reader_role_arns))
  }))
  global_rules = toset([for k, r in local.rules : k if r.global])
  notified     = toset([for k, r in local.rules : k if r.notify])
}

resource "aws_cloudwatch_event_rule" "this" {
  for_each      = toset(keys(local.rules))
  name          = "${local.prefix}-rule-sec-${each.key}"
  description   = "Security signal: ${each.key}"
  event_pattern = jsonencode(local.rules[each.key].pattern)
  # Read-only management events reach a rule only in this state.
  state = !var.enabled ? "DISABLED" : local.rules[each.key].read_only ? "ENABLED_WITH_ALL_CLOUDTRAIL_MANAGEMENT_EVENTS" : "ENABLED"
  tags  = { Name = "${local.prefix}-rule-sec-${each.key}", service = "rule" }
}

resource "aws_cloudwatch_event_target" "intake" {
  for_each  = aws_cloudwatch_event_rule.this
  rule      = each.value.name
  target_id = "intake"
  arn       = var.intake_queue_arn
  retry_policy {
    maximum_event_age_in_seconds = 86400
    maximum_retry_attempts       = 185
  }
  dead_letter_config {
    arn = var.dead_letter_queue_arn
  }
}

resource "aws_cloudwatch_event_target" "people" {
  for_each  = local.notified
  rule      = aws_cloudwatch_event_rule.this[each.key].name
  target_id = "people"
  arn       = var.notification_topic_arn
  # Only identifiers. Finding text can hold customer data and stays in the services.
  input_transformer {
    input_paths = {
      id      = "$.id"
      origin  = "$.source"
      type    = "$.detail-type"
      account = "$.account"
      region  = "$.region"
      time    = "$.time"
    }
    input_template = "{\"rule\": \"${local.prefix}-rule-sec-${each.key}\", \"event_id\": <id>, \"source\": <origin>, \"type\": <type>, \"account\": <account>, \"region\": <region>, \"time\": <time>}"
  }
  dead_letter_config {
    arn = var.dead_letter_queue_arn
  }
}

# --- us-east-1 ------------------------------------------------------------------------

resource "aws_cloudwatch_event_rule" "global" {
  for_each      = var.scope.region == "us-east-1" ? toset([]) : local.global_rules
  region        = "us-east-1"
  name          = "${local.prefix}-rule-sec-${each.key}"
  description   = "Forward to the home Region: ${each.key}"
  event_pattern = jsonencode(local.rules[each.key].pattern)
  state         = !var.enabled ? "DISABLED" : local.rules[each.key].read_only ? "ENABLED_WITH_ALL_CLOUDTRAIL_MANAGEMENT_EVENTS" : "ENABLED"
  tags          = { Name = "${local.prefix}-rule-sec-${each.key}", service = "rule" }
}

resource "aws_cloudwatch_event_target" "global" {
  for_each  = aws_cloudwatch_event_rule.global
  region    = "us-east-1"
  rule      = each.value.name
  target_id = "home-bus"
  arn       = "${local.home}:event-bus/default"
  role_arn  = aws_iam_role.forward.arn
}

resource "aws_iam_role" "forward" {
  name                 = "${local.prefix}-role-sec-event-forward"
  permissions_boundary = var.permissions_boundary_arn
  max_session_duration = 3600
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect    = "Allow"
      Action    = "sts:AssumeRole"
      Principal = { Service = "events.amazonaws.com" }
      Condition = {
        StringEquals = { "aws:SourceAccount" = var.scope.account_id }
        ArnLike      = { "aws:SourceArn" = "arn:aws:events:us-east-1:${var.scope.account_id}:rule/${local.prefix}-rule-sec-*" }
      }
    }]
  })
  tags = { Name = "${local.prefix}-role-sec-event-forward", service = "role" }
}

resource "aws_iam_role_policy" "forward" {
  name = "${local.prefix}-policy-sec-event-forward"
  role = aws_iam_role.forward.id
  policy = jsonencode({
    Version   = "2012-10-17"
    Statement = [{ Effect = "Allow", Action = "events:PutEvents", Resource = "${local.home}:event-bus/default" }]
  })
}

# --- Is the path itself alive? --------------------------------------------------------
#
# The copies in us-east-1 have no alarm of their own. The watch function of the threat response reads their
# FailedInvocations there every five minutes and tells people through the topics of the home Region.

resource "aws_cloudwatch_metric_alarm" "failed" {
  for_each            = aws_cloudwatch_event_rule.this
  alarm_name          = "${local.prefix}-alarm-sig-${each.key}"
  alarm_description   = "The security rule ${each.key} could not deliver an event."
  namespace           = "AWS/Events"
  metric_name         = "FailedInvocations"
  dimensions          = { RuleName = each.value.name }
  statistic           = "Sum"
  period              = 300
  evaluation_periods  = 1
  threshold           = 0
  comparison_operator = "GreaterThanThreshold"
  treat_missing_data  = "notBreaching"
  alarm_actions       = [var.notification_topic_arn]
  tags                = { Name = "${local.prefix}-alarm-sig-${each.key}", service = "alarm" }
}

# A failed event that reached the dead letter queue can be sent again, and that queue has its own alarm. This alarm is for
# the event that the dead letter queue refused too: only the service itself or CloudTrail still knows it.
resource "aws_cloudwatch_metric_alarm" "unkept" {
  for_each            = aws_cloudwatch_event_rule.this
  alarm_name          = "${local.prefix}-alarm-sig-${each.key}-unkept"
  alarm_description   = "The security rule ${each.key} lost an event: neither the target nor the dead letter queue took it."
  namespace           = "AWS/Events"
  metric_name         = "InvocationsFailedToBeSentToDlq"
  dimensions          = { RuleName = each.value.name }
  statistic           = "Sum"
  period              = 300
  evaluation_periods  = 1
  threshold           = 0
  comparison_operator = "GreaterThanThreshold"
  treat_missing_data  = "notBreaching"
  alarm_actions       = [var.notification_topic_arn]
  tags                = { Name = "${local.prefix}-alarm-sig-${each.key}-unkept", service = "alarm" }
}
