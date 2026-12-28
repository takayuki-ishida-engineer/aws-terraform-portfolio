variable "scope" {
  description = "Owning scope from the context module. Not authentication: the root restricts its provider."
  type        = object({ project = string, environment = string, partition = string, account_id = string, region = string })
  nullable    = false
  validation {
    condition     = var.scope.partition == "aws" && contains(["dev", "stg", "prod"], var.scope.environment) && can(regex("^[a-z]([a-z0-9-]{0,8}[a-z0-9])?$", var.scope.project)) && can(regex("^[0-9]{12}$", var.scope.account_id)) && can(regex("^[a-z]{2}(-[a-z]+)+-[0-9]$", var.scope.region))
    error_message = "scope needs partition aws, environment dev, stg or prod, a project token, a 12-digit account ID and a Region name."
  }
}

variable "engine_version" {
  description = "Exact Aurora PostgreSQL version (EXTERNAL INPUT: availability in the Region is read back before the first plan)."
  type        = string
  nullable    = false
  validation {
    condition     = can(regex("^1[5-9][.][0-9]{1,2}$", var.engine_version))
    error_message = "engine_version must be an exact major.minor version from 15 on."
  }
}

variable "database_name" {
  description = "First database. The bootstrap creates roles and schemas in it."
  type        = string
  nullable    = false
  validation {
    condition     = can(regex("^[a-z][a-z0-9_]{0,62}$", var.database_name)) && !contains(["postgres", "rdsadmin", "template0", "template1"], var.database_name)
    error_message = "database_name must be an own lowercase name."
  }
}

variable "keys" {
  description = "Domain keys: data (storage, insights), secret (security domain, bootstrap secret) and logs."
  type        = object({ data = string, secret = string, logs = string })
  nullable    = false
  validation {
    condition     = alltrue([for k in values(var.keys) : can(regex("^arn:aws:kms:${var.scope.region}:${var.scope.account_id}:key/[0-9a-f-]{36}$", k))]) && length(distinct(values(var.keys))) == 3
    error_message = "keys must be three different key ARNs of the same account and Region."
  }
}

variable "network" {
  description = "Isolated subnet group and the security group of the database_access module, which admits only named sources on 5432."
  type        = object({ subnet_group_name = string, security_group_id = string })
  nullable    = false
  validation {
    condition     = var.network.subnet_group_name != "default" && can(regex("^[a-z0-9._-]{1,255}$", var.network.subnet_group_name)) && can(regex("^sg-([0-9a-f]{8}|[0-9a-f]{17})$", var.network.security_group_id))
    error_message = "network needs an own subnet group and a security group."
  }
}

variable "instances" {
  description = "Instances by short name. PROD needs a writer and a reader in different zones; the lowest promotion tier takes over first."
  type        = map(object({ instance_class = string, availability_zone = string, promotion_tier = number }))
  nullable    = false
  validation {
    condition = (
      length(distinct([for i in values(var.instances) : i.availability_zone])) >= (var.scope.environment == "prod" ? 2 : 1) &&
      alltrue([for name, i in var.instances : can(regex("^[a-z0-9]{1,8}$", name)) && startswith(i.instance_class, "db.") && startswith(i.availability_zone, var.scope.region) && i.promotion_tier >= 0 && i.promotion_tier <= 15])
    )
    error_message = "instances needs db. classes in zones of this Region, in PROD at least two zones."
  }
}

variable "backup" {
  description = "Owner of the point-in-time window and its length. With aws_backup the number must equal delete_after_days of the continuous rule."
  type        = object({ owner = string, retention_days = number })
  nullable    = false
  validation {
    condition     = contains(["database", "aws_backup"], var.backup.owner) && var.backup.retention_days >= (var.scope.environment == "prod" ? 14 : 1) && var.backup.retention_days <= 35 && floor(var.backup.retention_days) == var.backup.retention_days
    error_message = "backup needs the owner database or aws_backup and 14 to 35 days in PROD."
  }
}

variable "diagnosis" {
  description = "Slow statement limit in milliseconds, days of Performance Insights (7, 731 or a multiple of 31; from 465 on with advanced Database Insights) and days of the database log."
  type        = object({ slow_statement_ms = optional(number, 1000), insights_days = optional(number, 7), log_retention_days = optional(number, 365) })
  default     = {}
  nullable    = false
  validation {
    condition = (
      var.diagnosis.slow_statement_ms >= 100 && var.diagnosis.slow_statement_ms <= 60000 &&
      (contains([7, 731], var.diagnosis.insights_days) || (var.diagnosis.insights_days % 31 == 0 && var.diagnosis.insights_days >= 31 && var.diagnosis.insights_days <= 713)) &&
      contains([90, 180, 365, 400, 731], var.diagnosis.log_retention_days)
    )
    error_message = "diagnosis is outside the documented values."
  }
}

variable "permissions_boundary_arn" {
  description = "Service boundary of the permissions_boundaries module."
  type        = string
  nullable    = false
  validation {
    condition     = can(regex("^arn:aws:iam::${var.scope.account_id}:policy/[A-Za-z0-9+=,.@_/-]+$", var.permissions_boundary_arn))
    error_message = "permissions_boundary_arn must be a policy of this account."
  }
}
