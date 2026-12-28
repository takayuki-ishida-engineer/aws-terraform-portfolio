# Planned changes of the size limits of own EC2 Auto Scaling groups (RB-05). Groups of EKS and
# of Karpenter are refused: their controllers own the size.
#
# A schedule changes only minimum and maximum. The desired number stays with scaling (-1), so
# a schedule never removes instances directly and never fights with a scaling policy. The
# minimum never goes below the floor, which keeps the service alive during a containment.
#
# Evidence: provider documentation of aws_autoscaling_schedule 6.72.0 (-1 leaves a value, an
# omitted value would mean 0).

locals {
  prefix = "${var.scope.project}-${var.scope.environment}"
}

resource "aws_autoscaling_schedule" "this" {
  for_each               = var.schedules
  scheduled_action_name  = "${local.prefix}-schedule-${each.key}"
  autoscaling_group_name = var.group.name
  recurrence             = each.value.recurrence
  time_zone              = each.value.time_zone
  min_size               = each.value.minimum
  max_size               = each.value.maximum
  desired_capacity       = -1
}
