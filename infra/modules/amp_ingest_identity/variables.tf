variable "expected_scope" {
  description = "Explicit project and AWS scope supplied by the observability root."
  type        = object({ project = string, environment = string, partition = string, region = string, account_id = string })
  nullable    = false
  validation {
    condition = try(
      can(regex("^[a-z][a-z0-9-]{0,14}[a-z0-9]$", var.expected_scope.project)) &&
      contains(["dev", "stg", "prod"], var.expected_scope.environment) &&
      var.expected_scope.partition == "aws" &&
      var.expected_scope.region == "ca-central-1" &&
      can(regex("^[0-9]{12}$", var.expected_scope.account_id)), false
    )
    error_message = "Provide a valid project, dev/stg/prod environment, aws partition, ca-central-1 region and 12-digit account."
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
  validation {
    condition     = try(var.name_prefix == "${var.expected_scope.project}-${var.expected_scope.environment}", false)
    error_message = "name_prefix must match the expected project and environment."
  }
}

variable "cluster_name" {
  description = "EKS cluster name for the Pod Identity association."
  type        = string
  nullable    = false
  validation {
    condition     = var.cluster_name == "${var.name_prefix}-eks"
    error_message = "Use the EKS cluster of the expected project and environment."
  }
}

variable "workspace_arn" {
  description = "AMP workspace ARN from infra/modules/amp_workspace (output workspace_arn)."
  type        = string
  nullable    = false
  validation {
    condition     = can(regex("^arn:${var.expected_scope.partition}:aps:${var.expected_scope.region}:${var.expected_scope.account_id}:workspace/ws-[0-9a-f-]+$", var.workspace_arn))
    error_message = "workspace_arn must be an AMP workspace ARN in the expected account and region."
  }
}

variable "service_accounts" {
  description = "Exact collector identities indexed by stable association keys."
  type = map(object({
    namespace = string
    name      = string
  }))
  nullable = false
  validation {
    condition = try(length(var.service_accounts) > 0 && alltrue([
      for key, account in var.service_accounts :
      alltrue([for label in [key, account.namespace, account.name] :
        can(regex("^[a-z0-9]([-a-z0-9]{0,61}[a-z0-9])?$", label))
      ]) &&
      !contains(["default", "kube-system", "kube-public", "kube-node-lease"], account.namespace) &&
      !(account.namespace == "monitoring" && account.name == "${var.expected_scope.project}-grafana")
    ]), false)
    error_message = "Supply nonempty DNS-label bindings outside reserved namespaces and the Grafana query identity."
  }
  validation {
    condition = try(length(distinct([
      for account in var.service_accounts : jsonencode([account.namespace, account.name])
    ])) == length(var.service_accounts), false)
    error_message = "Each namespace and ServiceAccount pair must be unique."
  }
}

variable "tags" {
  description = "Additional non-secret tags."
  type        = map(string)
  default     = {}
  nullable    = false
}

variable "permissions_boundary_arn" {
  description = "Permissions boundary of the ingest role (class workload of the permissions_boundaries module). Null keeps the role without a ceiling."
  type        = string
  default     = null
  validation {
    condition     = var.permissions_boundary_arn == null ? true : can(regex("^arn:aws:iam::[0-9]{12}:policy/[A-Za-z0-9+=,.@_/-]+$", var.permissions_boundary_arn))
    error_message = "permissions_boundary_arn must be a customer managed policy ARN."
  }
}
