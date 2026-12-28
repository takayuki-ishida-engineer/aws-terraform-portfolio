# Governance lock, isolated copies, shared settings and the network of the restore tests.
#
# Order of use (separate authorized actions, none of them is taken here):
#   1. main vault and plans (preimpl-backup-protection.tf) with an unset lock of their own
#   2. readback of the retention of every rule against the limits below
#   3. this file; first isolated copy and its readback
#   4. restore tests in the isolated network only

variable "backup_isolation" {
  description = "Reviewed inputs of the lock, of the isolated vault and of the shared settings."
  type = object({
    main_vault_name = string
    backup_role_arn = string
    backup_key_arn  = optional(string)
    lock            = object({ minimum_days = number, maximum_days = number })
    isolated        = object({ minimum_days = number, maximum_days = number, resources = map(object({ arn = string, type = string })) })
    region_settings = object({ mode = string, opt_in = optional(map(bool), {}), full_management = optional(map(bool), {}), readback = optional(map(bool), {}), sole_owner_decision = optional(string) })
    restore_network = object({ isolated_vpc_id = string, production_vpc_id = string, subnet_group_vpc_id = string, security_group_vpc_id = string, evidence_sha256 = string })
  })
  default = null

  validation {
    condition     = var.backup_isolation == null
    error_message = "M2a draft only. backup_isolation must remain null pending authorization."
  }
  validation {
    condition     = var.backup_isolation == null ? true : try(var.backup_protection.vault_lock, null) == null
    error_message = "One writer per lock: this file owns the lock of the main vault."
  }
  validation {
    condition = var.backup_isolation == null ? true : (
      var.backup_isolation.restore_network.isolated_vpc_id != var.backup_isolation.restore_network.production_vpc_id &&
      var.backup_isolation.restore_network.subnet_group_vpc_id == var.backup_isolation.restore_network.isolated_vpc_id &&
      var.backup_isolation.restore_network.security_group_vpc_id == var.backup_isolation.restore_network.isolated_vpc_id &&
      can(regex("^vpc-([0-9a-f]{8}|[0-9a-f]{17})$", var.backup_isolation.restore_network.isolated_vpc_id)) && can(regex("^[0-9a-f]{64}$", var.backup_isolation.restore_network.evidence_sha256))
    )
    error_message = "A restore test runs in an isolated VPC: subnet group and security group belong to it, and it is not the production VPC."
  }
}

module "backup_isolation" {
  source   = "../../../../modules/backup_isolation"
  for_each = var.backup_isolation == null ? {} : { this = var.backup_isolation }

  scope           = module.context.scope
  main_vault_name = each.value.main_vault_name
  backup_role_arn = each.value.backup_role_arn
  backup_key_arn  = each.value.backup_key_arn
  lock            = each.value.lock
  isolated        = each.value.isolated
  region_settings = each.value.region_settings
}

output "backup_isolation_candidate" {
  description = "Configured protection. No copy or restore was read back."
  value = var.backup_isolation == null ? null : {
    status               = "BLOCKED"
    activation_permitted = false
    isolation            = module.backup_isolation["this"].isolation
    restore_vpc_id       = var.backup_isolation.restore_network.isolated_vpc_id
    blockers             = ["FIRST_COPY_PENDING", "RESTORE_TEST_PENDING"]
  }
}
