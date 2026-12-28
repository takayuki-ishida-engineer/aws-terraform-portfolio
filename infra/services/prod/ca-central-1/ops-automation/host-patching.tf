# Patch window of standalone hosts (RB-08). The older maintenance window input stays empty,
# because it has no baseline, no target and no task.
#
# Order of use: package buckets in the endpoint policy (infra/catalog/patch-sources.json),
# window role, tag PatchGroup on the hosts, this file with enabled = false, one manual scan,
# then enabled = true.

variable "host_patching_design" {
  description = "Reviewed inputs of the patch window."
  type = object({
    hosts              = map(object({ instance_id = string, tag_keys = set(string), autoscaling_group = optional(string) }))
    window             = object({ schedule = string, time_zone = optional(string, "America/Toronto"), hours = optional(number, 3) })
    service_role_arn   = string
    log_group_name     = string
    approve_after_days = optional(number, 7)
    rejected_patches   = optional(set(string), [])
    enabled            = optional(bool, false)
  })
  default = null

  validation {
    condition     = var.host_patching_design == null
    error_message = "M2a draft only. host_patching_design must remain null pending authorization."
  }
  validation {
    condition     = var.host_patching_design == null ? true : !var.host_patching_design.enabled
    error_message = "The window starts switched off. Switching it on is a separate authorized change after the first scan."
  }
}

module "host_patching" {
  source   = "../../../../modules/host_patching"
  for_each = var.host_patching_design == null ? {} : { this = var.host_patching_design }

  scope              = module.context.scope
  enabled            = each.value.enabled
  hosts              = each.value.hosts
  window             = each.value.window
  service_role_arn   = each.value.service_role_arn
  log_group_name     = each.value.log_group_name
  approve_after_days = each.value.approve_after_days
  rejected_patches   = each.value.rejected_patches
  event_bus = {
    name     = "${module.context.scope.project}-${module.context.scope.environment}-eventbus-ops"
    role_arn = "arn:aws:iam::${module.context.scope.account_id}:role/${module.context.scope.project}-${module.context.scope.environment}-role-sec-ops-events"
  }
}

output "host_patching_candidate" {
  description = "Configured window. No host was scanned or patched."
  value = var.host_patching_design == null ? null : {
    status               = "BLOCKED"
    activation_permitted = false
    patching             = module.host_patching["this"].patching
    blockers             = ["PACKAGE_BUCKET_READBACK_PENDING", "FIRST_SCAN_PENDING"]
  }
}
