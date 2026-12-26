output "schedules" {
  description = "Planned limits by schedule. Nobody else may write scheduled actions of this group."
  value       = { for k, s in aws_autoscaling_schedule.this : k => { minimum = s.min_size, maximum = s.max_size, desired = s.desired_capacity } }
}
