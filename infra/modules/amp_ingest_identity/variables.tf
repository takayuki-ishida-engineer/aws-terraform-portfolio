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
  description = "EKS cluster name for the Pod Identity association."
  type        = string
  nullable    = false
}

variable "workspace_arn" {
  description = "AMP workspace ARN from infra/modules/amp_workspace (output workspace_arn)."
  type        = string
  nullable    = false
  validation {
    condition     = can(regex("^arn:aws:aps:[a-z0-9-]+:[0-9]{12}:workspace/ws-[A-Za-z0-9-]+$", var.workspace_arn))
    error_message = "workspace_arn must be an AMP workspace ARN."
  }
}

variable "service_accounts" {
  description = "Prometheus service accounts that remote-write (kube-prometheus-stack default: monitoring/<release>-kube-prometheus-prometheus)."
  type = map(object({
    namespace = string
    name      = string
  }))
  nullable = false
  validation {
    condition     = length(var.service_accounts) > 0 && alltrue([for v in values(var.service_accounts) : can(regex("^[a-z0-9]([-a-z0-9]*[a-z0-9])?$", v.namespace)) && can(regex("^[a-z0-9]([-.a-z0-9]*[a-z0-9])?$", v.name))])
    error_message = "service_accounts needs at least one entry with DNS-1123 namespace and name."
  }
}

variable "tags" {
  description = "Additional non-secret tags."
  type        = map(string)
  default     = {}
  nullable    = false
}
