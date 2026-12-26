variable "scope" {
  description = "Owning scope from the context module. Not authentication: the root restricts its provider."
  type        = object({ project = string, environment = string, partition = string, account_id = string, region = string })
  nullable    = false
  validation {
    condition     = var.scope.partition == "aws" && contains(["dev", "stg", "prod"], var.scope.environment) && can(regex("^[a-z]([a-z0-9-]{0,8}[a-z0-9])?$", var.scope.project)) && can(regex("^[0-9]{12}$", var.scope.account_id)) && can(regex("^[a-z]{2}(-[a-z]+)+-[0-9]$", var.scope.region))
    error_message = "scope needs partition aws, environment dev, stg or prod, a project token, a 12-digit account ID and a Region name."
  }
}

variable "main_vault_name" {
  description = "Vault of the backup_protection module. That module must leave its own lock unset."
  type        = string
  nullable    = false
  validation {
    condition     = startswith(var.main_vault_name, "${var.scope.project}-${var.scope.environment}-") && !endswith(var.main_vault_name, "-isolated")
    error_message = "main_vault_name must be the main vault of the same project and environment."
  }
}

variable "backup_role_arn" {
  description = "Backup role of the backup_protection module."
  type        = string
  nullable    = false
  validation {
    condition     = can(regex("^arn:aws:iam::${var.scope.account_id}:role/[A-Za-z0-9+=,.@_/-]+$", var.backup_role_arn))
    error_message = "backup_role_arn must be a role of this account."
  }
}

variable "backup_key_arn" {
  description = "Backup-domain key of the isolated vault. Null uses the service-owned key, which survives a loss of the own keys."
  type        = string
  default     = null
  validation {
    condition     = var.backup_key_arn == null || can(regex("^arn:aws:kms:${var.scope.region}:${var.scope.account_id}:key/[0-9a-f-]{36}$", var.backup_key_arn))
    error_message = "backup_key_arn must be a key ARN of the same account and Region."
  }
}

variable "lock" {
  description = "Governance lock of the main vault. Every rule of every plan must keep recovery points inside these limits."
  type        = object({ minimum_days = number, maximum_days = number })
  nullable    = false
  validation {
    condition     = var.lock.minimum_days >= 7 && var.lock.maximum_days >= var.lock.minimum_days && var.lock.maximum_days <= 3650
    error_message = "lock needs 7 to 3650 days."
  }
}

variable "isolated" {
  description = "Isolated copies: retention limits and the resources with their AWS Backup type."
  type        = object({ minimum_days = number, maximum_days = number, resources = map(object({ arn = string, type = string })) })
  nullable    = false
  validation {
    condition     = var.isolated.minimum_days >= 7 && var.isolated.maximum_days >= var.isolated.minimum_days && length(var.isolated.resources) >= 1 && alltrue([for r in values(var.isolated.resources) : startswith(r.arn, "arn:aws:") && !strcontains(r.arn, "*")])
    error_message = "isolated needs limits from 7 days on and exact resources."
  }
  validation {
    condition     = alltrue([for r in values(var.isolated.resources) : contains(local.copyable, r.type)])
    error_message = "AWS Backup cannot copy this type into an isolated vault. Protect it with its own service (for example Redshift snapshots) instead."
  }
}

variable "region_settings" {
  description = "Shared AWS Backup settings of the account and Region. create owns them, existing compares the readback with the need, disabled leaves them alone. Another project of the account can depend on them."
  type        = object({ mode = string, opt_in = optional(map(bool), {}), full_management = optional(map(bool), {}), readback = optional(map(bool), {}), sole_owner_decision = optional(string) })
  nullable    = false
  validation {
    condition     = contains(["create", "existing", "disabled"], var.region_settings.mode) && (var.region_settings.mode != "create" || can(regex("^OD-[A-Z0-9-]{3,40}$", var.region_settings.sole_owner_decision)))
    error_message = "Creating shared settings needs the ID of the decision that this project owns them alone."
  }
  validation {
    condition     = var.region_settings.mode != "existing" || (length(var.region_settings.readback) > 0 && alltrue([for name, wanted in var.region_settings.opt_in : !wanted || try(var.region_settings.readback[name], false)]))
    error_message = "The existing settings do not switch on every type that this project protects."
  }
}
