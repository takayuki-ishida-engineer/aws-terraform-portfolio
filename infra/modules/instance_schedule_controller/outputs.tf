output "ssm_operations_handoff" {
  description = "Inputs of the O5 ssm_operations configuration (schedule_group, queue_arn, scheduler_role_arn) and whether this schedule matches the crons that Closed Draft fixes."
  value = {
    schedule_group     = aws_scheduler_schedule_group.this.name
    queue_arn          = aws_sqs_queue.commands.arn
    scheduler_role_arn = aws_iam_role.scheduler.arn
    cron_expressions   = local.cron
    timezone           = var.schedule.timezone
    compatible         = local.ssm_operations_compatible
  }
}

output "queue_arns" {
  description = "Command queue and DLQ ARNs."
  value       = { commands = aws_sqs_queue.commands.arn, dlq = aws_sqs_queue.dlq.arn }
}

output "function_arns" {
  description = "Controller and watchdog function ARNs."
  value       = { controller = module.controller.function_arn, watchdog = module.watchdog.function_arn }
}

output "alarm_names" {
  description = "All alarm names (failure classes of the architecture text)."
  value       = sort(concat([for a in aws_cloudwatch_metric_alarm.this : a.alarm_name], [for a in aws_cloudwatch_metric_alarm.operation : a.alarm_name], [aws_cloudwatch_metric_alarm.watchdog_heartbeat.alarm_name, aws_cloudwatch_metric_alarm.schedule_drift.alarm_name]))
}

output "metric_namespace" {
  description = "Custom metric namespace of the controller and watchdog."
  value       = local.namespace
}
