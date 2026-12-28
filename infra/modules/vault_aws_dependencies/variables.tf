variable "name_prefix" {
  description = "Required <project>-<env> naming prefix."
  type        = string
  nullable    = false
  validation {
    condition     = can(regex("^[a-z][a-z0-9-]{0,18}[a-z0-9]$", var.name_prefix))
    error_message = "name_prefix must be 2-20 lowercase letters, digits or hyphens."
  }
}

variable "expected_scope" {
  description = "Account and Region of the key."
  type = object({
    account_id = string
    region     = string
  })
  nullable = false
  validation {
    condition     = can(regex("^[0-9]{12}$", var.expected_scope.account_id)) && can(regex("^[a-z]{2}-[a-z]+-[0-9]$", var.expected_scope.region))
    error_message = "expected_scope needs a 12-digit account_id and a Region name."
  }
}

variable "cluster_name" {
  description = "EKS cluster name for the Pod Identity association."
  type        = string
  nullable    = false
}

variable "vault_namespace" {
  description = "Namespace of the Vault Helm release."
  type        = string
  default     = "vault"
  nullable    = false
}

variable "vault_service_account" {
  description = "Vault server service account (chart default: the release name, vault)."
  type        = string
  default     = "vault"
  nullable    = false
}

variable "key_deletion_window_days" {
  description = "KMS key deletion window."
  type        = number
  default     = 30
  nullable    = false
  validation {
    condition     = var.key_deletion_window_days >= 7 && var.key_deletion_window_days <= 30
    error_message = "key_deletion_window_days must be 7-30."
  }
}

variable "tags" {
  description = "Additional non-secret tags."
  type        = map(string)
  default     = {}
  nullable    = false
}

variable "permissions_boundary_arn" {
  description = "Permissions boundary of the server role (class workload of the permissions_boundaries module). Null keeps the role without a ceiling."
  type        = string
  default     = null
  validation {
    condition     = var.permissions_boundary_arn == null ? true : can(regex("^arn:aws:iam::[0-9]{12}:policy/[A-Za-z0-9+=,.@_/-]+$", var.permissions_boundary_arn))
    error_message = "permissions_boundary_arn must be a customer managed policy ARN."
  }
}
