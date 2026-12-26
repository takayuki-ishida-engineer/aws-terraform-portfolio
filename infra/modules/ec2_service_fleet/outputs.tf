output "fleet" {
  description = "References for the runbook RB-16, the threat response and the monitoring."
  value = {
    autoscaling_group_name  = local.name
    launch_template_id      = aws_launch_template.this.id
    latest_template_version = aws_launch_template.this.latest_version
    role_name               = local.role
    recovery_alarm_names    = [for a in aws_cloudwatch_metric_alarm.recover : a.alarm_name]
    automatic_containment   = var.size.minimum >= 3
  }
}
