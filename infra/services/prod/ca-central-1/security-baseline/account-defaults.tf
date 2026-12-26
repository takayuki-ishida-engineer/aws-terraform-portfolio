# Account and Region defaults (IMDSv2, encryption, public access). They are singletons:
# the PROD account must be used by this project only, or the owner of the account keeps
# them and this input stays null.

variable "account_security_defaults" {
  description = "Default EBS key and the confirmation that this State owns the account singletons."
  type        = object({ ebs_key_arn = string, sole_owner = bool })
  default     = null

  validation {
    condition     = var.account_security_defaults == null
    error_message = "M2a draft only. account_security_defaults must remain null pending authorization."
  }
  validation {
    condition     = var.account_security_defaults == null ? true : var.account_security_defaults.sole_owner
    error_message = "A shared account needs one agreed owner for its defaults before this State may set them."
  }
}

module "account_security_defaults" {
  source   = "../../../../modules/account_security_defaults"
  for_each = var.account_security_defaults == null ? {} : { this = var.account_security_defaults }

  scope       = module.context.scope
  ebs_key_arn = each.value.ebs_key_arn
}

output "account_security_defaults_candidate" {
  description = "Configured defaults. Existing resources are not changed by them."
  value       = { for k, m in module.account_security_defaults : k => m.settings }
}
