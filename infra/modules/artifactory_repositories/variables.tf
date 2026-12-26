variable "name_prefix" {
  description = "Required <project>-<env> prefix for repository keys."
  type        = string
  nullable    = false
  validation {
    condition     = can(regex("^[a-z][a-z0-9-]{0,18}[a-z0-9]$", var.name_prefix))
    error_message = "name_prefix must be 2-20 lowercase letters, digits or hyphens."
  }
}

variable "upstream_registry_url" {
  description = "Optional upstream registry URL cached by the remote repository (for example a vendor registry). null = no remote repository."
  type        = string
  default     = null
  validation {
    condition     = var.upstream_registry_url == null || can(regex("^https://[a-z0-9.-]+/?$", var.upstream_registry_url))
    error_message = "upstream_registry_url must be an https registry root URL without credentials or path."
  }
}

variable "tag_retention" {
  description = "Tags kept per image in the local repository."
  type        = number
  default     = 10
  nullable    = false
  validation {
    condition     = var.tag_retention >= 1 && var.tag_retention <= 1000 && floor(var.tag_retention) == var.tag_retention
    error_message = "tag_retention must be a whole number from 1 to 1000."
  }
}

variable "max_unique_tags" {
  description = "Maximum unique tags per image in the local repository (0 = unlimited)."
  type        = number
  default     = 50
  nullable    = false
  validation {
    condition     = var.max_unique_tags >= 0 && var.max_unique_tags <= 10000 && floor(var.max_unique_tags) == var.max_unique_tags
    error_message = "max_unique_tags must be a whole number from 0 (unlimited) to 10000."
  }
}

variable "xray_index" {
  description = "Index repositories with JFrog Xray (requires an Xray subscription)."
  type        = bool
  default     = false
  nullable    = false
}
