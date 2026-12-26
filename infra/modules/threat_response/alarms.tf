# Is the response itself working? The names do not start with alarm-sec-, so that an
# alarm about the response never becomes a signal for the response.

locals {
  alarms = merge(
    { for k in ["intake-dlq", "actions-dlq", "rules-dlq"] : "messages-${k}" => {
      namespace  = "AWS/SQS", metric = "ApproximateNumberOfMessagesVisible", statistic = "Maximum", period = 60, threshold = 0, missing = "notBreaching"
      dimensions = { QueueName = "${local.prefix}-sqs-${local.queues[k].name}" }, text = "Events or operations could not be processed. Read them, remove the cause and send them back."
    } },
    { for k in ["intake", "actions"] : "age-${k}" => {
      namespace  = "AWS/SQS", metric = "ApproximateAgeOfOldestMessage", statistic = "Maximum", period = 60, threshold = k == "intake" ? 600 : 300, missing = "notBreaching"
      dimensions = { QueueName = "${local.prefix}-sqs-${local.queues[k].name}" }, text = "The queue is not read. Signals still reach people directly."
    } },
    { for f, name in local.function : "errors-${f}" => {
      namespace  = "AWS/Lambda", metric = "Errors", statistic = "Sum", period = 300, threshold = 0, missing = "notBreaching"
      dimensions = { FunctionName = name }, text = "The response function failed."
    } },
    { for m in ["EventNotProcessed", "ForwardingFailed", "IntakeSilent", "NotificationFailed", "OperationFailed", "OperationUnfinished"] : "event-${lower(m)}" => {
      namespace  = local.namespace, metric = m, statistic = "Sum", period = 300, threshold = 0, missing = "notBreaching"
      dimensions = {}, text = "Reported by the response functions: ${m}."
    } },
  )
}

resource "aws_cloudwatch_metric_alarm" "this" {
  for_each            = local.alarms
  alarm_name          = "${local.prefix}-alarm-response-${each.key}"
  alarm_description   = each.value.text
  namespace           = each.value.namespace
  metric_name         = each.value.metric
  dimensions          = each.value.dimensions
  statistic           = each.value.statistic
  period              = each.value.period
  evaluation_periods  = 1
  threshold           = each.value.threshold
  comparison_operator = "GreaterThanThreshold"
  treat_missing_data  = each.value.missing
  actions_enabled     = var.enabled
  alarm_actions       = [for t in aws_sns_topic.this : t.arn]
  tags                = { Name = "${local.prefix}-alarm-response-${each.key}", service = "alarm" }
}

# The sign of life of the watch function. No data for 15 minutes is the failure.
resource "aws_cloudwatch_metric_alarm" "watch" {
  alarm_name          = "${local.prefix}-alarm-response-watch"
  alarm_description   = "The watch function has not completed for 15 minutes."
  namespace           = local.namespace
  metric_name         = "WatchCompleted"
  statistic           = "Sum"
  period              = 300
  evaluation_periods  = 3
  datapoints_to_alarm = 3
  threshold           = 1
  comparison_operator = "LessThanThreshold"
  treat_missing_data  = "breaching"
  actions_enabled     = var.enabled
  alarm_actions       = [for t in aws_sns_topic.this : t.arn]
  tags                = { Name = "${local.prefix}-alarm-response-watch", service = "alarm" }
}
