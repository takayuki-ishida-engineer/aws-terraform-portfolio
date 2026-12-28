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

variable "cluster_name" {
  type     = string
  nullable = false
  validation {
    condition     = try(var.cluster_name == "${var.expected_scope.project}-${var.expected_scope.environment}-eks", false)
    error_message = "Use the EKS cluster of the expected project and environment."
  }
}

variable "workspace_arn" {
  type     = string
  nullable = false
  validation {
    condition     = can(regex("^arn:aws:aps:${var.expected_scope.region}:${var.expected_scope.account_id}:workspace/ws-[0-9a-f-]+$", var.workspace_arn))
    error_message = "Use a complete AMP workspace ARN in the expected region and account."
  }
}

variable "namespace" {
  type     = string
  nullable = false
  validation {
    condition     = var.namespace == "monitoring"
    error_message = "The Grafana query identity requires the monitoring namespace."
  }
}

variable "service_account" {
  type     = string
  nullable = false
  validation {
    condition = try(
      var.service_account == "${var.expected_scope.project}-grafana" &&
      can(regex("^[a-z0-9]([-a-z0-9]{0,61}[a-z0-9])?$", var.service_account)), false
    )
    error_message = "Use the project Grafana ServiceAccount as a DNS label of at most 63 characters."
  }
}

variable "tags" {
  type     = map(string)
  default  = {}
  nullable = false
}

variable "permissions_boundary_arn" {
  description = "Permissions boundary of the query role (class workload of the permissions_boundaries module). Null keeps the role without a ceiling."
  type        = string
  default     = null
  validation {
    condition     = var.permissions_boundary_arn == null ? true : can(regex("^arn:aws:iam::[0-9]{12}:policy/[A-Za-z0-9+=,.@_/-]+$", var.permissions_boundary_arn))
    error_message = "permissions_boundary_arn must be a customer managed policy ARN."
  }
}
