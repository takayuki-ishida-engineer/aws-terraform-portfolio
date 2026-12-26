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
  description = "EKS cluster name (eks_platform cluster_name, <prefix>-eks). Scopes every tag condition."
  type        = string
  nullable    = false
  validation {
    condition     = can(regex("^[0-9A-Za-z][A-Za-z0-9_-]{0,99}$", var.cluster_name))
    error_message = "cluster_name must be a valid EKS cluster name."
  }
}

variable "node_role_arn" {
  description = "Existing EKS node role ARN (eks_platform role_arns.nodes) that Karpenter passes to EC2. It already has an EC2_LINUX access entry through the managed node groups."
  type        = string
  nullable    = false
  validation {
    condition     = can(regex("^arn:aws:iam::${var.expected_scope.account_id}:role/([A-Za-z0-9_+=,.@-]+/)*[A-Za-z0-9_+=,.@-]{1,64}$", var.node_role_arn))
    error_message = "node_role_arn must be a same-account IAM role ARN."
  }
}

variable "namespace" {
  description = "Controller namespace (official guide: kube-system)."
  type        = string
  default     = "kube-system"
  nullable    = false
}

variable "service_account" {
  description = "Controller service account (official chart default: karpenter)."
  type        = string
  default     = "karpenter"
  nullable    = false
}

variable "node_instance_profile_name" {
  description = "Prepared instance profile of the node role, used by EC2NodeClass spec.instanceProfile. The controller then has no right to create, tag or delete profiles and needs no IAM endpoint. Null keeps profiles created by the controller (spec.role)."
  type        = string
  default     = null
  validation {
    condition     = var.node_instance_profile_name == null || can(regex("^[A-Za-z0-9+=,.@_-]{1,128}$", var.node_instance_profile_name))
    error_message = "node_instance_profile_name must be a plain instance profile name."
  }
}

variable "enable_zonal_shift" {
  description = "Attach the official zonal-shift read policy and set settings.enableZonalShift in the chart."
  type        = bool
  default     = false
  nullable    = false
}

variable "tags" {
  description = "Additional non-secret tags. Module-owned Name and service tags take precedence."
  type        = map(string)
  default     = {}
  nullable    = false
}

variable "queue_kms_key_arn" {
  description = "Optional same-account customer managed KMS key for the interruption queue (replaces SQS-managed SSE). Its key policy must admit events.amazonaws.com."
  type        = string
  default     = null
  validation {
    condition     = var.queue_kms_key_arn == null || can(regex("^arn:aws:kms:${var.expected_scope.region}:${var.expected_scope.account_id}:key/[0-9a-f-]{36}$", var.queue_kms_key_arn))
    error_message = "queue_kms_key_arn must be null or a same-account, same-Region KMS key ARN."
  }
}
