# Pre-implementation (local branch asset): EKS add-ons and AZ-local node pools that
# the Core platform root (eks_platform) does not own. Both inputs follow the root's
# M2a rule: they stay null, so nothing is created and the existing activation state is
# unchanged. Re-homed here from earlier eks_platform edits so the Core module, its
# addresses and its closure-pinned checker stay unchanged.
#
# - eks_cluster_addons: eks-pod-identity-agent (needed by every Pod Identity
#   association in preimpl-identities.tf and by the observability root's CloudWatch
#   agent) and the optional aws-ebs-csi-driver with its Pod Identity role
#   (kubernetes/platform-storage StorageClass), and (pass 8) the optional
#   snapshot-controller for VolumeSnapshots of persistent volumes.
# - zonal_node_groups: optional always-on pools, one managed node group (one ASG) per
#   AZ, beside the platform group. Values come from the platform outputs
#   (role_arns.nodes, security_group_ids.nodes) and network outputs (private subnet
#   IDs per AZ). Application workers stay with Karpenter.

variable "eks_cluster_addons" {
  description = "EKS add-on candidate: verified eks-pod-identity-agent version and optional EBS CSI driver (version, optional customer managed KMS key)."
  type = object({
    pod_identity_agent_addon_version = string
    ebs_csi_driver = optional(object({
      addon_version = string
      kms_key_arn   = optional(string)
    }))
    snapshot_controller = optional(object({
      addon_version = string
    }))
  })
  default = null
  validation {
    condition     = var.eks_cluster_addons == null
    error_message = "M2a draft only. eks_cluster_addons must remain null pending authorization."
  }
}

variable "zonal_node_groups" {
  description = "AZ-local managed node pools keyed by purpose (for example sys). Each pool gets one managed node group per AZ of subnet_ids_by_az."
  type = map(object({
    kubernetes_version     = string
    node_role_arn          = string
    node_security_group_id = string
    subnet_ids_by_az       = map(list(string))
    node_pool = object({
      ami_type        = optional(string, "AL2023_x86_64_STANDARD")
      release_version = optional(string)
      instance_types  = list(string)
      capacity_type   = optional(string, "ON_DEMAND")
      disk_size_gib   = optional(number, 50)
      min_size        = number
      desired_size    = number
      max_size        = number
    })
    ebs_kms_key_arn   = optional(string)
    kubernetes_labels = optional(map(string), {})
    kubernetes_taints = optional(list(object({ key = string, value = optional(string), effect = string })), [])
    node_repair       = optional(bool, false)
  }))
  default = null
  validation {
    condition     = var.zonal_node_groups == null
    error_message = "M2a draft only. zonal_node_groups must remain null pending authorization."
  }
}

module "eks_cluster_addons" {
  source   = "../../../../modules/eks_cluster_addons"
  for_each = var.eks_cluster_addons == null ? {} : { candidate = var.eks_cluster_addons }

  expected_scope                   = local.preimpl_expected_scope
  name_prefix                      = local.preimpl_name_prefix
  cluster_name                     = local.preimpl_cluster_name
  pod_identity_agent_addon_version = each.value.pod_identity_agent_addon_version
  ebs_csi_driver                   = each.value.ebs_csi_driver
  snapshot_controller              = each.value.snapshot_controller
}

module "zonal_node_groups" {
  source   = "../../../../modules/eks_zonal_node_groups"
  for_each = var.zonal_node_groups == null ? {} : var.zonal_node_groups

  expected_scope         = local.preimpl_expected_scope
  name_prefix            = local.preimpl_name_prefix
  purpose                = each.key
  cluster_name           = local.preimpl_cluster_name
  kubernetes_version     = each.value.kubernetes_version
  node_role_arn          = each.value.node_role_arn
  node_security_group_id = each.value.node_security_group_id
  subnet_ids_by_az       = each.value.subnet_ids_by_az
  node_pool              = each.value.node_pool
  ebs_kms_key_arn        = each.value.ebs_kms_key_arn
  kubernetes_labels      = each.value.kubernetes_labels
  kubernetes_taints      = each.value.kubernetes_taints
  node_repair            = each.value.node_repair
  default_tags           = { project = var.scope.project, env = var.scope.environment, managed = "terraform" }
}

output "eks_cluster_addons_candidate" {
  value = { for k, m in module.eks_cluster_addons : k => { pod_identity_agent_addon_arn = m.pod_identity_agent_addon_arn, ebs_csi_driver = m.ebs_csi_driver, snapshot_controller_addon_arn = m.snapshot_controller_addon_arn } }
}

output "zonal_node_groups_candidate" {
  value = { for k, m in module.zonal_node_groups : k => { node_group_arns_by_az = m.node_group_arns_by_az, launch_template_id = m.launch_template_id } }
}
