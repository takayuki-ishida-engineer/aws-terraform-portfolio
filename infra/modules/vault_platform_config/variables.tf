variable "name_prefix" {
  description = "Required <project>-<env> naming prefix (descriptions only)."
  type        = string
  nullable    = false
}

variable "applications" {
  description = "Application namespaces (key) and the service account allowed to read apps/<namespace>/* from KV v2."
  type = map(object({
    service_account = string
  }))
  default  = {}
  nullable = false
  validation {
    condition     = alltrue([for k, v in var.applications : can(regex("^[a-z0-9]([-a-z0-9]*[a-z0-9])?$", k)) && can(regex("^[a-z0-9]([-.a-z0-9]*[a-z0-9])?$", v.service_account))])
    error_message = "applications keys and service accounts must be DNS-1123 names."
  }
}

variable "token_ttl_seconds" {
  description = "Vault token TTL issued to application roles (max TTL is four times this)."
  type        = number
  default     = 3600
  nullable    = false
  validation {
    condition     = var.token_ttl_seconds >= 300 && var.token_ttl_seconds <= 86400
    error_message = "token_ttl_seconds must be 300-86400."
  }
}
