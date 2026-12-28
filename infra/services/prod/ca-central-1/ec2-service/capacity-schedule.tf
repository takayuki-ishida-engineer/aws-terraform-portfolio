# Planned size limits of the service fleet (RB-05). It works only on the group of
# service-fleet.tf; the size of cluster nodes belongs to EKS and Karpenter.

variable "capacity_schedules" {
  description = "Schedules that raise and lower the limits of the fleet, between its minimum and maximum."
  type        = map(object({ recurrence = string, time_zone = optional(string, "America/Toronto"), minimum = number, maximum = number }))
  default     = null

  validation {
    condition     = var.capacity_schedules == null
    error_message = "M2a draft only. capacity_schedules must remain null pending authorization."
  }
  validation {
    condition     = var.capacity_schedules == null ? true : var.service_fleet != null
    error_message = "A schedule needs the fleet of this root."
  }
}

module "capacity_schedule" {
  source   = "../../../../modules/capacity_schedule"
  for_each = var.capacity_schedules == null ? {} : { this = var.capacity_schedules }

  scope = module.context.scope
  group = {
    name     = module.ec2_service_fleet["this"].fleet.autoscaling_group_name
    tag_keys = ["Name", "env", "managed", "project", "response", "service"]
    floor    = var.service_fleet.size.minimum
    ceiling  = var.service_fleet.size.maximum
  }
  schedules = each.value
}

output "capacity_schedule_candidate" {
  description = "Planned limits. No schedule ran."
  value       = var.capacity_schedules == null ? null : { status = "BLOCKED", activation_permitted = false, schedules = module.capacity_schedule["this"].schedules }
}
