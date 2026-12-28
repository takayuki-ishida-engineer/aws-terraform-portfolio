output "canaries" {
  description = "Configured checks. SuccessPercent of a stopped canary is no proof of health."
  value = {
    names       = local.names
    running     = { for k, c in aws_synthetics_canary.this : k => c.start_canary }
    alarm_names = { for k, a in aws_cloudwatch_metric_alarm.failed : k => a.alarm_name }
    runtime     = var.runtime
  }
}
