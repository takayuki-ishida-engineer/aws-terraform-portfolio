# Customer managed keys of the PROD account. The older configuration input of this root
# is not connected, because its module accepts only the synthetic account.

variable "domain_keys" {
  description = "Administrators of the six keys and the few roles that call KMS directly. This root comes before every root that takes a key reference."
  type = object({
    administrator_role_arns  = set(string)
    direct_use_role_arns     = optional(map(set(string)), {})
    volume_service_role_arns = optional(set(string), [])
    workflow_environments    = optional(set(string), [])
  })
  default = null

  validation {
    condition     = var.domain_keys == null
    error_message = "M2a draft only. domain_keys must remain null pending authorization."
  }

  validation {
    condition     = var.domain_keys == null ? true : var.scope.account_id != "000000000000"
    error_message = "The six keys need the reviewed PROD account, never the synthetic one."
  }
}

module "kms_domain_keys" {
  source   = "../../../../modules/kms_domain_keys"
  for_each = var.domain_keys == null ? {} : { this = var.domain_keys }

  scope                      = module.context.scope
  administrator_role_arns    = each.value.administrator_role_arns
  direct_use_role_arns       = each.value.direct_use_role_arns
  volume_service_role_arns   = each.value.volume_service_role_arns
  workflow_environment_names = each.value.workflow_environments
}

output "domain_keys_candidate" {
  description = "Key references for the consuming roots and the policy digests for the readback."
  value = var.domain_keys == null ? null : {
    status               = "BLOCKED"
    activation_permitted = false
    scope                = module.context.scope
    key_ref              = module.kms_domain_keys["this"].key_ref
    policy_sha256        = module.kms_domain_keys["this"].policy_sha256
  }
}

output "audit_key_reference_candidate" {
  description = "Same shape as the audit_key_reference input of the security-baseline root."
  value = var.domain_keys == null ? null : {
    schema_version       = 1
    status               = "BLOCKED"
    scope                = module.context.scope
    activation_permitted = false
    logs                 = module.kms_domain_keys["this"].audit_delivery
  }
}
