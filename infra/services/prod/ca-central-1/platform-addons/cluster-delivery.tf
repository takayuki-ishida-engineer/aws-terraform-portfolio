# Managed Argo CD and the access entries of the cluster.
#
# Order of use (separate authorized actions, none of them is taken here):
#   1. protected bootstrap: namespaces, admission policies, roles of the access table
#      (kubernetes/platform-bootstrap/admission/render_admission.py) and their readback
#   2. this file: capability with namespace rights, then the access entries
#   3. readback of the effective rights: the automatic access policies, the association and
#      one refused request per admission policy
# An unread or wider right stops the use of Argo CD.

variable "cluster_delivery" {
  description = "Reviewed inputs of the managed Argo CD and of the access entries."
  type = object({
    boundary_arn      = string
    identity          = object({ instance_arn = string, region = string, viewer_group_ids = set(string), operator_group_ids = set(string) })
    vpc_endpoint_ids  = set(string)
    admission_receipt = object({ policies = set(string), bundle_sha256 = string })
    access_entries    = optional(map(string), {})
    other_principals  = optional(set(string), [])
  })
  default = null

  validation {
    condition     = var.cluster_delivery == null
    error_message = "M2a draft only. cluster_delivery must remain null pending authorization."
  }
  validation {
    condition     = var.cluster_delivery == null ? true : try(var.configuration.argocd_capability, null) == null
    error_message = "One writer per capability: the fixture module and this file exclude each other."
  }
  validation {
    condition     = var.cluster_delivery == null ? true : try(local.selection_bound && local.selection_functions.gitops_argocd, false)
    error_message = "Argo CD delivery belongs to the Argo CD selection of this environment."
  }
}

module "argocd_delivery" {
  source   = "../../../../modules/argocd_delivery"
  for_each = var.cluster_delivery == null ? {} : { this = var.cluster_delivery }

  scope                    = module.context.scope
  cluster_name             = "${module.context.scope.project}-${module.context.scope.environment}-eks"
  permissions_boundary_arn = each.value.boundary_arn
  identity                 = each.value.identity
  vpc_endpoint_ids         = each.value.vpc_endpoint_ids
  admission_receipt        = each.value.admission_receipt
}

module "cluster_access_entries" {
  source   = "../../../../modules/cluster_access_entries"
  for_each = var.cluster_delivery == null ? {} : { this = var.cluster_delivery }

  scope                    = module.context.scope
  cluster_name             = "${module.context.scope.project}-${module.context.scope.environment}-eks"
  forbidden_principal_arns = setunion(each.value.other_principals, [module.argocd_delivery[each.key].delivery.role_arn])
  entries                  = each.value.access_entries
}

output "cluster_delivery_candidate" {
  description = "Configured delivery path. Effective rights need a readback."
  value = var.cluster_delivery == null ? null : {
    status               = "BLOCKED"
    activation_permitted = false
    delivery             = module.argocd_delivery["this"].delivery
    groups               = module.cluster_access_entries["this"].groups
    blockers             = ["ADMISSION_READBACK_PENDING", "EFFECTIVE_RIGHTS_READBACK_PENDING", "RELEASE_LOCK_PENDING"]
  }
}
