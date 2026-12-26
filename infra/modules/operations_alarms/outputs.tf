output "alarms" {
  description = "Created groups, and the resource names that the missing groups still need. A missing group is reported, never silent."
  value = {
    groups    = [for a in aws_cloudwatch_composite_alarm.group : a.alarm_name]
    members   = sort(concat([for a in aws_cloudwatch_metric_alarm.fixed : a.alarm_name], [for a in aws_cloudwatch_metric_alarm.expected : a.alarm_name]))
    detectors = [for d in aws_cloudwatch_log_anomaly_detector.this : d.detector_name]
    not_created = { for group in setsubtract(keys(local.catalog), keys(local.active)) :
      group => sort(tolist(setsubtract(local.needed[group], keys(var.resources))))
    }
  }
}
