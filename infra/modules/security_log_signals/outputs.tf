output "alarm_names" {
  description = "Alarms that become signals of the response intake."
  value       = sort(concat([for a in aws_cloudwatch_metric_alarm.logs : a.alarm_name], [for a in aws_cloudwatch_metric_alarm.web : a.alarm_name]))
}

output "query_names" {
  description = "Saved investigation queries."
  value       = sort([for q in aws_cloudwatch_query_definition.this : q.name])
}
