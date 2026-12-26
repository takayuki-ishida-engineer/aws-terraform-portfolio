variable "expected_scope" {
  description = "Explicit workload scope; the root restricts the provider account and Region."
  type        = object({ environment = string, partition = string, region = string, account_id = string })
  nullable    = false
  validation {
    condition     = contains(["dev", "stg", "prod"], var.expected_scope.environment) && var.expected_scope.partition == "aws" && var.expected_scope.region == "ca-central-1" && can(regex("^[0-9]{12}$", var.expected_scope.account_id))
    error_message = "Expected scope must identify dev/stg/prod, aws, ca-central-1 and an explicit 12-digit account."
  }
}

variable "name_prefix" {
  description = "Required <project>-<env> naming prefix."
  type        = string
  nullable    = false
  validation {
    condition     = can(regex("^[a-z][a-z0-9-]{0,18}[a-z0-9]$", var.name_prefix))
    error_message = "name_prefix must be 2-20 lowercase letters, digits or hyphens."
  }
}

variable "cluster_name" {
  description = "Existing EKS cluster name (eks_platform output cluster_name, <prefix>-eks)."
  type        = string
  nullable    = false
  validation {
    condition     = can(regex("^[0-9A-Za-z][A-Za-z0-9_-]{0,99}$", var.cluster_name))
    error_message = "cluster_name must be a valid EKS cluster name."
  }
}

variable "pod_identity_agent_addon_version" {
  description = "Externally verified eks-pod-identity-agent add-on version (vX.Y.Z-eksbuild.N), for example from aws eks describe-addon-versions run by an operator. Required: EKS Pod Identity associations (Karpenter controller, CloudWatch Observability agent, EBS CSI, workloads) need the agent."
  type        = string
  nullable    = false
  validation {
    condition     = can(regex("^v[0-9]+\\.[0-9]+\\.[0-9]+-eksbuild\\.[0-9]+$", var.pod_identity_agent_addon_version))
    error_message = "pod_identity_agent_addon_version must be vX.Y.Z-eksbuild.N."
  }
}

variable "ebs_csi_driver" {
  description = "Optional Amazon EBS CSI driver add-on: externally verified add-on version (vX.Y.Z-eksbuild.N) and an optional customer managed KMS key for encrypted volumes. null (Module Default) creates nothing."
  type = object({
    addon_version = string
    kms_key_arn   = optional(string)
  })
  default = null
  validation {
    condition     = var.ebs_csi_driver == null || can(regex("^v[0-9]+\\.[0-9]+\\.[0-9]+-eksbuild\\.[0-9]+$", try(var.ebs_csi_driver.addon_version, "")))
    error_message = "ebs_csi_driver.addon_version must be vX.Y.Z-eksbuild.N."
  }
  validation {
    condition     = try(var.ebs_csi_driver.kms_key_arn, null) == null || can(regex("^arn:aws:kms:ca-central-1:${var.expected_scope.account_id}:key/[0-9a-f-]{36}$", try(var.ebs_csi_driver.kms_key_arn, "")))
    error_message = "ebs_csi_driver.kms_key_arn must be a same-account ca-central-1 KMS key ARN (no alias, no wildcard)."
  }
}

variable "snapshot_controller" {
  description = "Optional CSI snapshot controller add-on (snapshot-controller, pass 8): externally verified add-on version (vX.Y.Z-eksbuild.N). Installs the VolumeSnapshot CRDs and controller used by kubernetes/platform-storage/volumesnapshotclass-ebs.template.yaml; needs the EBS CSI driver. null (Module Default) creates nothing."
  type = object({
    addon_version = string
  })
  default = null
  validation {
    condition     = var.snapshot_controller == null || can(regex("^v[0-9]+\\.[0-9]+\\.[0-9]+-eksbuild\\.[0-9]+$", try(var.snapshot_controller.addon_version, "")))
    error_message = "snapshot_controller.addon_version must be vX.Y.Z-eksbuild.N."
  }
  validation {
    condition     = var.snapshot_controller == null || var.ebs_csi_driver != null
    error_message = "snapshot_controller needs ebs_csi_driver: snapshots are taken by the EBS CSI driver."
  }
}

variable "tags" {
  description = "Additional resource tags; the root's provider default_tags supply project, env and managed."
  type        = map(string)
  default     = {}
  nullable    = false
}

variable "permissions_boundary_arn" {
  description = "Permissions boundary of the EBS CSI role (class controller of the permissions_boundaries module). Null keeps the role without a ceiling."
  type        = string
  default     = null
  validation {
    condition     = var.permissions_boundary_arn == null ? true : can(regex("^arn:aws:iam::[0-9]{12}:policy/[A-Za-z0-9+=,.@_/-]+$", var.permissions_boundary_arn))
    error_message = "permissions_boundary_arn must be a customer managed policy ARN."
  }
}
