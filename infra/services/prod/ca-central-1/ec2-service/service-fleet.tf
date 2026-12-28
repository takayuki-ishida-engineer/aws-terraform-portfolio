# EC2 service fleet of this root. The older configuration input is not connected, because its
# module accepts only the synthetic account and creates no group.
#
# Order of use: admitted image, workload boundary, data key with the Auto Scaling
# service-linked role, then this file. A new image is a new launch template version that the
# approved refresh (RB-16) rolls out.

variable "service_fleet" {
  description = "Reviewed inputs of the fleet and of the recovery alarms."
  type = object({
    purpose                 = string
    image                   = object({ id = string, root_device_name = string, evidence_sha256 = string })
    instance_type           = string
    data_key_arn            = string
    network                 = object({ private_subnet_ids = set(string), security_group_ids = set(string) })
    size                    = optional(object({ minimum = optional(number, 3), maximum = optional(number, 6) }), {})
    boundary_arn            = string
    service_statements      = optional(string)
    target_group_arns       = optional(set(string), [])
    launch_template_version = optional(number, 1)
    standalone_instance_ids = optional(map(string), {})
  })
  default = null

  validation {
    condition     = var.service_fleet == null
    error_message = "M2a draft only. service_fleet must remain null pending authorization."
  }
}

module "ec2_service_fleet" {
  source   = "../../../../modules/ec2_service_fleet"
  for_each = var.service_fleet == null ? {} : { this = var.service_fleet }

  scope                    = module.context.scope
  purpose                  = each.value.purpose
  image                    = each.value.image
  instance_type            = each.value.instance_type
  data_key_arn             = each.value.data_key_arn
  network                  = each.value.network
  size                     = each.value.size
  permissions_boundary_arn = each.value.boundary_arn
  service_statements       = each.value.service_statements
  target_group_arns        = each.value.target_group_arns
  launch_template_version  = each.value.launch_template_version
  standalone_instance_ids  = each.value.standalone_instance_ids
}

output "service_fleet_candidate" {
  description = "Configured fleet. No instance was started, replaced or recovered."
  value = var.service_fleet == null ? null : {
    status               = "BLOCKED"
    activation_permitted = false
    fleet                = module.ec2_service_fleet["this"].fleet
    blockers             = ["IMAGE_ADMISSION_PENDING", "REPLACEMENT_EXERCISE_PENDING"]
  }
}
