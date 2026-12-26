variable "scope" {
  description = "Owning scope from the context module. Not authentication: the root restricts its provider."
  type        = object({ project = string, environment = string, partition = string, account_id = string, region = string })
  nullable    = false
  validation {
    condition     = var.scope.partition == "aws" && contains(["dev", "stg", "prod"], var.scope.environment) && can(regex("^[a-z]([a-z0-9-]{0,8}[a-z0-9])?$", var.scope.project)) && can(regex("^[0-9]{12}$", var.scope.account_id)) && can(regex("^[a-z]{2}(-[a-z]+)+-[0-9]$", var.scope.region))
    error_message = "scope needs partition aws, environment dev, stg or prod, a project token, a 12-digit account ID and a Region name."
  }
}

variable "administrator_role_arns" {
  description = "Data lake administrators: the deployment role and, with Security Lake, its service administrator. The list replaces the one in the account, so existing administrators must be read first."
  type        = set(string)
  nullable    = false
  validation {
    condition     = length(var.administrator_role_arns) >= 1 && length(var.administrator_role_arns) <= 5 && alltrue([for a in var.administrator_role_arns : can(regex("^arn:aws:iam::${var.scope.account_id}:role/[A-Za-z0-9+=,.@_/-]+$", a))])
    error_message = "Name one to five roles of this account. IAMAllowedPrincipals and users are no administrators."
  }
}

variable "locations" {
  description = "S3 locations by name with the role that Lake Formation uses to read them."
  type        = map(object({ bucket_prefix_arn = string, role_arn = string }))
  default     = {}
  nullable    = false
  validation {
    condition     = alltrue([for l in values(var.locations) : can(regex("^arn:aws:s3:::${var.scope.project}-${var.scope.environment}-s3-[a-z0-9-]+(/[A-Za-z0-9!_.*'()/-]*)?$", l.bucket_prefix_arn)) && can(regex("^arn:aws:iam::${var.scope.account_id}:role/", l.role_arn))])
    error_message = "locations are buckets of this project with a role of this account."
  }
}

variable "grants" {
  description = "Explicit rights by name: one role, one database, exact tables and permissions. A role that queries through another service needs its own grant."
  type        = map(object({ principal_arn = string, database = string, tables = set(string), permissions = optional(set(string), ["DESCRIBE", "SELECT"]) }))
  nullable    = false
  validation {
    condition = length(var.grants) >= 1 && alltrue([for g in values(var.grants) : (
      can(regex("^arn:aws:iam::${var.scope.account_id}:role/[A-Za-z0-9+=,.@_/-]+$", g.principal_arn)) && length(g.tables) >= 1 && !contains(g.tables, "*") && !startswith(g.database, "amazon_security_lake") &&
      length(setsubtract(g.permissions, ["DELETE", "DESCRIBE", "INSERT", "SELECT"])) == 0
    )])
    error_message = "A grant names a role, tables without a wildcard and only DESCRIBE, SELECT, INSERT or DELETE. Tables of Security Lake are never granted here."
  }
}

variable "security_lake_query" {
  description = "Query access of the warehouse to Security Lake sources. The external ID is an agreed name, no secret. Null creates no subscriber."
  type        = object({ sources = set(string), external_id = string })
  default     = null
  validation {
    condition     = var.security_lake_query == null ? true : length(var.security_lake_query.sources) >= 1 && length(setsubtract(var.security_lake_query.sources, ["CLOUD_TRAIL_MGMT", "EKS_AUDIT", "ROUTE53", "SH_FINDINGS", "VPC_FLOW", "WAF"])) == 0 && can(regex("^[A-Za-z0-9_-]{8,64}$", var.security_lake_query.external_id))
    error_message = "security_lake_query needs native sources and an external ID of 8 to 64 characters."
  }
}
