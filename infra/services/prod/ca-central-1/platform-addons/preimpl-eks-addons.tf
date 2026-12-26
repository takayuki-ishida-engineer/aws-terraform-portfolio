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

variable "compute_reference" {
  type = object({
    schema_version         = number
    scope                  = object({ project = string, environment = string, partition = string, account_id = string, region = string })
    cluster_name           = string
    cluster_arn            = string
    kubernetes_version     = string
    node_role_arn          = string
    node_security_group_id = string
    vpc_id                 = string
    cluster_subnet_keys    = set(string)
    core_node_group_arn    = string
    core_node_subnet_keys  = set(string)
    active_workload_az     = string
  })
  default = null

  validation {
    condition = var.compute_reference == null ? true : try(
      var.compute_reference.schema_version == 1 && var.compute_reference.scope == var.scope &&
      var.compute_reference.cluster_name == "${local.preimpl_name_prefix}-eks" &&
      var.compute_reference.cluster_arn == "arn:aws:eks:${var.scope.region}:${var.scope.account_id}:cluster/${var.compute_reference.cluster_name}" &&
      can(regex("^arn:aws:iam::${var.scope.account_id}:role/([A-Za-z0-9+=,.@_-]+/)*[A-Za-z0-9+=,.@_-]{1,64}$", var.compute_reference.node_role_arn)) &&
      !strcontains(var.compute_reference.node_role_arn, ":role/aws-service-role/") &&
      can(regex("^sg-([0-9a-f]{8}|[0-9a-f]{17})$", var.compute_reference.node_security_group_id)) &&
      can(regex("^vpc-([0-9a-f]{8}|[0-9a-f]{17})$", var.compute_reference.vpc_id)) &&
      can(regex("^1[.][0-9]{2}$", var.compute_reference.kubernetes_version)) &&
      can(regex("^arn:aws:eks:${var.scope.region}:${var.scope.account_id}:nodegroup/${var.compute_reference.cluster_name}/[A-Za-z0-9_-]+/[A-Za-z0-9-]+$", var.compute_reference.core_node_group_arn)) &&
      can(regex("^${var.scope.region}[a-z]$", var.compute_reference.active_workload_az)) &&
      length(var.compute_reference.cluster_subnet_keys) > 0 && length(var.compute_reference.core_node_subnet_keys) > 0 &&
      alltrue([for k in var.compute_reference.cluster_subnet_keys : trimspace(k) != ""]) &&
    length(setsubtract(var.compute_reference.core_node_subnet_keys, var.compute_reference.cluster_subnet_keys)) == 0, false)
    error_message = "Require the scoped platform cluster, node identity and nonempty core subnet subset."
  }
}

variable "compute_network_reference" {
  type = object({
    interface_version     = number
    scope                 = object({ project = string, environment = string, partition = string, account_id = string, region = string })
    vpc_id                = string
    private_subnet_ids    = map(string)
    public_subnet_ids     = map(string)
    subnet_azs            = object({ private = map(string) })
    subnet_az_ids         = object({ private = map(string) })
    nat_gateway_ids_by_az = map(string)
    routing_mode          = string
  })
  default = null

  validation {
    condition = try(alltrue([
      for compute_subnets in [try(concat(values(var.compute_network_reference.private_subnet_ids), values(var.compute_network_reference.public_subnet_ids)), [])] : (
        var.compute_network_reference == null ? true : try(
          var.compute_network_reference.interface_version == 2 && var.compute_network_reference.scope == var.scope &&
          var.compute_network_reference.routing_mode == "per_az" &&
          can(regex("^vpc-([0-9a-f]{8}|[0-9a-f]{17})$", var.compute_network_reference.vpc_id)) &&
          length(compute_subnets) == length(distinct(compute_subnets)) &&
          alltrue([for id in compute_subnets : can(regex("^subnet-([0-9a-f]{8}|[0-9a-f]{17})$", id))]) &&
          length(var.compute_network_reference.private_subnet_ids) > 0 &&
          keys(var.compute_network_reference.private_subnet_ids) == keys(var.compute_network_reference.subnet_azs.private) &&
          keys(var.compute_network_reference.private_subnet_ids) == keys(var.compute_network_reference.subnet_az_ids.private) &&
          alltrue([for k, az in var.compute_network_reference.subnet_azs.private :
            can(regex("^${var.scope.region}[a-z]$", az)) &&
            can(regex("^[a-z]+[0-9]+-az[0-9]+$", var.compute_network_reference.subnet_az_ids.private[k])) &&
            alltrue([for j, other in var.compute_network_reference.subnet_azs.private :
              (az == other) == (var.compute_network_reference.subnet_az_ids.private[k] == var.compute_network_reference.subnet_az_ids.private[j])
            ])
          ]) &&
          alltrue([for az, id in var.compute_network_reference.nat_gateway_ids_by_az :
            can(regex("^${var.scope.region}[a-z]$", az)) && can(regex("^nat-([0-9a-f]{8}|[0-9a-f]{17})$", id))
          ]) &&
          (var.compute_reference == null ? true : (
            var.compute_reference.vpc_id == var.compute_network_reference.vpc_id &&
            length(setsubtract(var.compute_reference.cluster_subnet_keys, keys(var.compute_network_reference.private_subnet_ids))) == 0
        )), false)
      )
    ]), false)
    error_message = "Require network_v2 with matching VPC, private cluster keys, unique subnets and consistent AZ metadata."
  }
}

locals {
  compute_subnets = try(concat(values(var.compute_network_reference.private_subnet_ids), values(var.compute_network_reference.public_subnet_ids)), [])
}

variable "compute_key_ref" {
  type    = object({ keys = map(object({ key_arn = string, alias_name = string })) })
  default = null

  validation {
    condition = var.compute_key_ref == null ? true : try(
      toset(keys(var.compute_key_ref.keys)) == toset(["logs", "data", "ops", "security", "backup", "eks-secrets"]) &&
      length(distinct([for k in var.compute_key_ref.keys : k.key_arn])) == 6 &&
      alltrue([for domain, k in var.compute_key_ref.keys :
        k.alias_name == "alias/${var.scope.project}-${var.scope.environment}-kms-${domain}" &&
        can(regex("^arn:aws:kms:${var.scope.region}:${var.scope.account_id}:key/[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$", k.key_arn))
    ]), false)
    error_message = "Supply exactly six distinct in-scope KMS keys with canonical domain aliases."
  }
}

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
    condition = var.eks_cluster_addons == null ? true : try(
      var.compute_reference != null && (try(var.eks_cluster_addons.ebs_csi_driver.kms_key_arn, null) == null ? true :
    var.eks_cluster_addons.ebs_csi_driver.kms_key_arn == var.compute_key_ref.keys["data"].key_arn), false)
    error_message = "Add-ons require platform metadata and any CSI CMK must match the data key."
  }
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
    condition = var.zonal_node_groups == null ? true : try(
      var.compute_reference != null && var.compute_network_reference != null &&
      alltrue([for pool in values(var.zonal_node_groups) :
        pool.kubernetes_version == var.compute_reference.kubernetes_version &&
        pool.node_role_arn == var.compute_reference.node_role_arn &&
        pool.node_security_group_id == var.compute_reference.node_security_group_id &&
        (pool.ebs_kms_key_arn == null ? true : pool.ebs_kms_key_arn == var.compute_key_ref.keys["data"].key_arn) &&
        length(flatten(values(pool.subnet_ids_by_az))) == length(distinct(flatten(values(pool.subnet_ids_by_az)))) &&
        length(pool.subnet_ids_by_az) > 0 &&
        alltrue([for az, ids in pool.subnet_ids_by_az :
          (var.scope.environment == "dev" ? az == var.compute_reference.active_workload_az : contains(keys(var.compute_network_reference.nat_gateway_ids_by_az), az)) &&
          length(ids) > 0 && alltrue([for id in ids : contains([
            for k in var.compute_reference.cluster_subnet_keys : var.compute_network_reference.private_subnet_ids[k]
            if var.compute_network_reference.subnet_azs.private[k] == az
          ], id)])
        ])
    ]), false)
    error_message = "Pool assertions must match platform identity, data CMK and distinct selected private subnets in eligible AZs."
  }
  validation {
    condition     = var.zonal_node_groups == null
    error_message = "M2a draft only. zonal_node_groups must remain null pending authorization."
  }
}

module "eks_cluster_addons" {
  source                   = "../../../../modules/eks_cluster_addons"
  for_each                 = var.eks_cluster_addons == null ? {} : { candidate = var.eks_cluster_addons }
  permissions_boundary_arn = try(var.role_boundaries.controller, null)

  expected_scope                   = local.preimpl_expected_scope
  name_prefix                      = local.preimpl_name_prefix
  cluster_name                     = var.compute_reference.cluster_name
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
  cluster_name           = var.compute_reference.cluster_name
  kubernetes_version     = var.compute_reference.kubernetes_version
  node_role_arn          = var.compute_reference.node_role_arn
  node_security_group_id = var.compute_reference.node_security_group_id
  subnet_ids_by_az = {
    for az, requested in each.value.subnet_ids_by_az : az => sort([
      for k, id in var.compute_network_reference.private_subnet_ids : id
      if contains(var.compute_reference.cluster_subnet_keys, k) && var.compute_network_reference.subnet_azs.private[k] == az && contains(requested, id)
    ])
  }
  node_pool         = each.value.node_pool
  ebs_kms_key_arn   = each.value.ebs_kms_key_arn
  kubernetes_labels = each.value.kubernetes_labels
  kubernetes_taints = each.value.kubernetes_taints
  node_repair       = each.value.node_repair
  default_tags      = { project = var.scope.project, env = var.scope.environment, managed = "terraform" }
}

output "eks_cluster_addons_candidate" {
  value = { for k, m in module.eks_cluster_addons : k => { pod_identity_agent_addon_arn = m.pod_identity_agent_addon_arn, ebs_csi_driver = m.ebs_csi_driver, snapshot_controller_addon_arn = m.snapshot_controller_addon_arn } }
}

output "zonal_node_groups_candidate" {
  value = { for k, m in module.zonal_node_groups : k => { node_group_arns_by_az = m.node_group_arns_by_az, launch_template_id = m.launch_template_id, node_group_names_by_az = m.node_group_names_by_az, autoscaling_group_names_by_az = m.autoscaling_group_names_by_az, subnet_ids_by_az = m.subnet_ids_by_az } }
}
