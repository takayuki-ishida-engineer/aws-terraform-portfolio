# Pre-implementation (local branch asset): Pod Identity based platform add-on
# identities for this root. Every input follows the root's M2a rule: it stays null,
# so nothing is created and the existing activation state is unchanged.
#
# - karpenter_controller supersedes configuration.karpenter_prereqs for the controller
#   role and interruption queue (Pod Identity instead of an exact trust JSON; the
#   Karpenter v1 EC2NodeClass role field manages the instance profile). The two are
#   mutually exclusive. karpenter_prereqs creates nothing today, so no state moves.
# - vault_aws_dependencies is used only when secrets_management = hashicorp_vault.
# - workload_identity binds the platform-owned ServiceAccount <project>-application in
#   <project>-app (kubernetes/platform/istio/application-security.yaml).
# All three need the eks-pod-identity-agent add-on (eks_cluster_addons in
# preimpl-eks-addons.tf of this root).

locals {
  preimpl_expected_scope = { environment = var.scope.environment, partition = var.scope.partition, region = var.scope.region, account_id = var.scope.account_id }
  preimpl_name_prefix    = "${var.scope.project}-${var.scope.environment}"
  preimpl_cluster_name   = "${var.scope.project}-${var.scope.environment}-eks"
}

variable "karpenter_controller" {
  description = "Karpenter controller identity candidate: the existing node role ARN (platform output role_arns.nodes) and the zonal shift option."
  type = object({
    node_role_arn      = string
    enable_zonal_shift = optional(bool, false)
    queue_kms_key_arn  = optional(string)
  })
  default = null
  validation {
    condition     = var.karpenter_controller == null
    error_message = "M2a draft only. karpenter_controller must remain null pending authorization."
  }
  validation {
    condition     = var.karpenter_controller == null || try(var.configuration.karpenter_prereqs, null) == null
    error_message = "karpenter_controller and configuration.karpenter_prereqs are mutually exclusive."
  }
}

variable "vault_aws_dependencies" {
  description = "Vault server AWS dependencies candidate (awskms seal key, Pod Identity role). Requires secrets_management = hashicorp_vault."
  type = object({
    key_deletion_window_days = optional(number, 30)
  })
  default = null
  validation {
    condition     = var.vault_aws_dependencies == null
    error_message = "M2a draft only. vault_aws_dependencies must remain null pending authorization."
  }
}

variable "workload_identity" {
  description = "Application workload identity candidate: exact application secret ARNs, their KMS keys and IAM database users (resource ID from the database root output database_iam_auth_resource_id_candidate)."
  type = map(object({
    namespace           = string
    service_account     = string
    secret_arns         = optional(set(string), [])
    secret_kms_key_arns = optional(set(string), [])
    database_iam_auth = optional(object({
      resource_id = string
      db_users    = set(string)
    }))
  }))
  default = null
  validation {
    condition     = var.workload_identity == null
    error_message = "M2a draft only. workload_identity must remain null pending authorization."
  }
}

module "karpenter_controller" {
  source   = "../../../../modules/karpenter_controller"
  for_each = var.karpenter_controller == null ? {} : { candidate = var.karpenter_controller }

  expected_scope     = local.preimpl_expected_scope
  name_prefix        = local.preimpl_name_prefix
  cluster_name       = local.preimpl_cluster_name
  node_role_arn      = each.value.node_role_arn
  enable_zonal_shift = each.value.enable_zonal_shift
  queue_kms_key_arn  = each.value.queue_kms_key_arn
}

module "vault_aws_dependencies" {
  source   = "../../../../modules/vault_aws_dependencies"
  for_each = var.vault_aws_dependencies == null ? {} : { candidate = var.vault_aws_dependencies }

  expected_scope           = { account_id = var.scope.account_id, region = var.scope.region }
  name_prefix              = local.preimpl_name_prefix
  cluster_name             = local.preimpl_cluster_name
  key_deletion_window_days = each.value.key_deletion_window_days
}

module "workload_identity" {
  source   = "../../../../modules/workload_identity"
  for_each = var.workload_identity == null ? {} : var.workload_identity

  expected_scope      = local.preimpl_expected_scope
  name_prefix         = local.preimpl_name_prefix
  application         = each.key
  cluster_name        = local.preimpl_cluster_name
  namespace           = each.value.namespace
  service_account     = each.value.service_account
  secret_arns         = each.value.secret_arns
  secret_kms_key_arns = each.value.secret_kms_key_arns
  database_iam_auth   = each.value.database_iam_auth
}

output "karpenter_controller_candidate" {
  value = { for k, m in module.karpenter_controller : k => { controller_role_arn = m.controller_role_arn, interruption_queue_name = m.interruption_queue_name, helm_settings = m.helm_settings } }
}

output "vault_aws_dependencies_candidate" {
  value = { for k, m in module.vault_aws_dependencies : k => { unseal_key_arn = m.unseal_key_arn, server_role_arn = m.server_role_arn, helm_seal_inputs = m.helm_seal_inputs } }
}

output "workload_identity_candidate" {
  value = { for k, m in module.workload_identity : k => { role_arn = m.role_arn, binding = m.binding } }
}
