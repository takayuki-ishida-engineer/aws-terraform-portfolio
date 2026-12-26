# Ceilings of the PROD identities: permissions boundaries of this account and the
# preventive policies of the organization. The boundary ARN and digest of the service
# class fill service_identity_boundary_reference after an independent review.

variable "permissions_boundaries" {
  description = "Inputs of the project boundaries: workload VPC, NAT addresses and the exact roles that may be passed."
  type = object({
    vpc_id             = string
    nat_public_ips     = set(string)
    passable_role_arns = optional(set(string), [])
  })
  default = null

  validation {
    condition     = var.permissions_boundaries == null
    error_message = "M2a draft only. permissions_boundaries must remain null pending authorization."
  }
}

variable "organization_guardrails" {
  description = "Only for the State of the management account or of a delegated administrator for policies. A workload account cannot own these policies."
  type = object({
    administration_account_id = string
    organization_id           = string
    exempt_role_arns          = set(string)
    target_ids                = optional(set(string), [])
  })
  default = null

  validation {
    condition     = var.organization_guardrails == null
    error_message = "M2a draft only. organization_guardrails must remain null pending authorization."
  }
  validation {
    condition     = var.organization_guardrails == null ? true : var.organization_guardrails.administration_account_id == var.scope.account_id && var.permissions_boundaries == null
    error_message = "Organization policies need their own State in the administrating account, separate from the workload boundaries."
  }
}

module "permissions_boundaries" {
  source   = "../../../../modules/permissions_boundaries"
  for_each = var.permissions_boundaries == null ? {} : { this = var.permissions_boundaries }

  scope              = module.context.scope
  network            = { vpc_id = each.value.vpc_id, nat_public_ips = each.value.nat_public_ips }
  passable_role_arns = each.value.passable_role_arns
}

module "org_security_guardrails" {
  source   = "../../../../modules/org_security_guardrails"
  for_each = var.organization_guardrails == null ? {} : { this = var.organization_guardrails }

  scope            = module.context.scope
  organization_id  = each.value.organization_id
  exempt_role_arns = each.value.exempt_role_arns
  target_ids       = each.value.target_ids
}

output "permission_ceilings_candidate" {
  description = "Boundary identities with their digests and the organization policy documents. No grant and no attachment evidence."
  value = {
    status               = "BLOCKED"
    activation_permitted = false
    boundaries           = { for k, m in module.permissions_boundaries : k => { arns = m.policy_arns, sha256 = m.policy_sha256 } }
    organization         = { for k, m in module.org_security_guardrails : k => { types = { for name, d in m.documents : name => d.type }, attachments = m.attachments } }
  }
}
