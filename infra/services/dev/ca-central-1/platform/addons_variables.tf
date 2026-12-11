# Pre-implementation (local branch asset): optional eks_platform add-ons (EKS Pod
# Identity Agent, Amazon EBS CSI driver). Both stay null here, so the existing
# activation state is unchanged; the null-only validations are removed only by an
# authorized change that also supplies externally verified add-on versions.

variable "pod_identity_agent_addon_version" {
  description = "eks-pod-identity-agent add-on version (EKS DescribeAddonVersions API). Prerequisite of every Pod Identity association."
  type        = string
  default     = null
  validation {
    condition     = var.pod_identity_agent_addon_version == null
    error_message = "Pre-implementation only. pod_identity_agent_addon_version must remain null pending authorization."
  }
}

variable "ebs_csi_driver" {
  description = "aws-ebs-csi-driver add-on version and optional customer managed KMS key for encrypted gp3 volumes."
  type = object({
    addon_version = string
    kms_key_arn   = optional(string)
  })
  default = null
  validation {
    condition     = var.ebs_csi_driver == null
    error_message = "Pre-implementation only. ebs_csi_driver must remain null pending authorization."
  }
}

output "ebs_csi_driver_candidate" {
  description = "EBS CSI add-on and role ARNs, or null while the input stays null."
  value       = module.eks_platform.ebs_csi_driver
}
