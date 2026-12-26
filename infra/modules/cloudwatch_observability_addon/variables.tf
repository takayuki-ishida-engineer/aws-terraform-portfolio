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
  description = "EKS cluster name (eks_platform cluster_name)."
  type        = string
  nullable    = false
}

variable "addon_version" {
  description = "Externally verified amazon-cloudwatch-observability add-on version for the cluster's Kubernetes version. Pod Identity needs v3.1.0 or later."
  type        = string
  nullable    = false
  validation {
    condition     = can(regex("^v[0-9]+\\.[0-9]+\\.[0-9]+-eksbuild\\.[0-9]+$", var.addon_version)) && try(tonumber(regex("^v([0-9]+)\\.([0-9]+)", var.addon_version)[0]) > 3 || (tonumber(regex("^v([0-9]+)\\.([0-9]+)", var.addon_version)[0]) == 3 && tonumber(regex("^v([0-9]+)\\.([0-9]+)", var.addon_version)[1]) >= 1), false)
    error_message = "addon_version must be vX.Y.Z-eksbuild.N and at least v3.1.0 (EKS Pod Identity support)."
  }
}

variable "application_signals" {
  description = "Enable Application Signals metrics and traces (APM selection cloudwatch_application_signals)."
  type        = bool
  default     = true
  nullable    = false
}

variable "enhanced_container_insights" {
  description = "Enable Container Insights with enhanced observability."
  type        = bool
  default     = true
  nullable    = false
}

variable "agent_resources" {
  description = "Optional agent.resources override (documented defaults: requests 250m/128Mi, limits 500m/512Mi)."
  type = object({
    requests = object({ cpu = string, memory = string })
    limits   = object({ cpu = string, memory = string })
  })
  default = null
}

variable "tags" {
  description = "Additional non-secret tags."
  type        = map(string)
  default     = {}
  nullable    = false
}

variable "permissions_boundary_arn" {
  description = "Permissions boundary of the agent role (class workload of the permissions_boundaries module). Null keeps the role without a ceiling."
  type        = string
  default     = null
  validation {
    condition     = var.permissions_boundary_arn == null ? true : can(regex("^arn:aws:iam::[0-9]{12}:policy/[A-Za-z0-9+=,.@_/-]+$", var.permissions_boundary_arn))
    error_message = "permissions_boundary_arn must be a customer managed policy ARN."
  }
}
