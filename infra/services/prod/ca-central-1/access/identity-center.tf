# Identity Center facts that an ARN cannot show, the read-only audit profiles and the
# boundary of the Developer profile. An account instance and an organization instance
# have the same ARN form, but only the organization instance manages the member accounts.

variable "identity_center_attestation" {
  description = "Owner-supplied readback of the Identity Center instance (sso-admin ListInstances and the console MFA setting). Configuration evidence, no credential."
  type = object({
    instance_arn     = string
    instance_type    = string
    owner_account_id = string
    mfa_mode         = string
    observed_at      = string
    evidence_sha256  = string
  })
  default = null

  validation {
    condition = var.identity_center_attestation == null ? true : (
      can(regex("^arn:aws:sso:::instance/ssoins-[A-Za-z0-9.-]{16}$", var.identity_center_attestation.instance_arn)) &&
      can(regex("^[0-9]{12}$", var.identity_center_attestation.owner_account_id)) &&
      can(regex("^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z$", var.identity_center_attestation.observed_at)) &&
      can(regex("^[0-9a-f]{64}$", var.identity_center_attestation.evidence_sha256))
    )
    error_message = "The attestation needs the instance ARN, its owner account, a UTC time and the digest of the readback."
  }
  validation {
    condition     = var.identity_center_attestation == null ? true : var.identity_center_attestation.instance_type == "ORGANIZATION"
    error_message = "An account instance cannot assign permission sets to member accounts. Only an organization instance is accepted."
  }
  validation {
    condition     = var.identity_center_attestation == null ? true : var.identity_center_attestation.mfa_mode == "ALWAYS_ON"
    error_message = "People need a second factor at every sign-in."
  }
}

variable "audit_access" {
  description = "Profiles for auditors, incident investigators, port forwarding through the access host (its Name tag) and, with response, for the people who approve a containment."
  type = object({
    evidence_bucket_arns = set(string)
    evidence_key_arns    = set(string)
    access_host_name     = optional(string)
    response = optional(object({
      table_arn              = string
      action_queue_arn       = string
      intake_queue_arn       = string
      dead_letter_queue_arns = list(string)
      key_arn                = string
      operation_workflow_arn = optional(string)
    }))
  })
  default = null

  validation {
    condition     = var.audit_access == null
    error_message = "M2a draft only. audit_access must remain null pending authorization."
  }
  validation {
    condition     = var.audit_access == null ? true : var.identity_center_attestation != null
    error_message = "The audit profiles need an attested organization instance."
  }
}

module "iam_audit_access" {
  source   = "../../../../modules/iam_audit_access"
  for_each = var.audit_access == null ? {} : { this = var.audit_access }

  name_prefix          = "${var.scope.project}-${var.scope.environment}-access"
  project_tag          = var.scope.project
  instance_arn         = var.identity_center_attestation.instance_arn
  target_region        = var.scope.region
  evidence_bucket_arns = each.value.evidence_bucket_arns
  evidence_key_arns    = each.value.evidence_key_arns
  response             = each.value.response
  host_access          = each.value.access_host_name == null ? null : { account_id = var.scope.account_id, host_name = each.value.access_host_name }
}

# The person boundary (permissions_boundaries module) must exist in each target account
# before the profile is provisioned. It keeps routes, gateways and firewalls out of reach.
resource "aws_ssoadmin_permissions_boundary_attachment" "developer" {
  for_each           = module.iam_access
  instance_arn       = var.configuration.identity_center.instance_arn
  permission_set_arn = each.value.developer_permission_set_arn
  permissions_boundary {
    customer_managed_policy_reference {
      name = "${var.scope.project}-${var.scope.environment}-policy-boundary-person"
      path = "/"
    }
  }

  lifecycle {
    precondition {
      condition = try(
        var.identity_center_attestation.instance_arn == var.configuration.identity_center.instance_arn &&
        var.identity_center_attestation.owner_account_id != var.scope.account_id, false
      )
      error_message = "Permission sets need the attested organization instance, and a workload account must not own it."
    }
  }
}

output "people_access_candidate" {
  description = "Read-only profiles and the bounded Developer profile. No account assignment is created."
  value = {
    status               = "BLOCKED"
    activation_permitted = false
    audit_profiles       = { for k, m in module.iam_audit_access : k => m.permission_set_arns }
    host_access_profile  = [for m in module.iam_audit_access : m.host_access_permission_set_arn != null]
    bounded_profiles     = sort(keys(aws_ssoadmin_permissions_boundary_attachment.developer))
    attested             = var.identity_center_attestation != null
  }
}
