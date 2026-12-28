variable "scope" {
  description = "Owning scope from the context module. Not authentication: the root restricts its provider."
  type        = object({ project = string, environment = string, partition = string, account_id = string, region = string })
  nullable    = false
  validation {
    condition     = var.scope.partition == "aws" && contains(["dev", "stg", "prod"], var.scope.environment) && can(regex("^[a-z]([a-z0-9-]{0,8}[a-z0-9])?$", var.scope.project)) && can(regex("^[0-9]{12}$", var.scope.account_id)) && can(regex("^[a-z]{2}(-[a-z]+)+-[0-9]$", var.scope.region))
    error_message = "scope needs partition aws, environment dev, stg or prod, a project token, a 12-digit account ID and a Region name."
  }
}

variable "lifecycle_state" {
  description = "active or retired. Deleting the stored data is never a Terraform change."
  type        = string
  default     = "active"
  nullable    = false
  validation {
    condition     = contains(["active", "retired"], var.lifecycle_state)
    error_message = "lifecycle_state is active or retired; a purge needs its own approved operation."
  }
}

variable "kms_key_arn" {
  description = "Security-domain key of the lake. It must stay enabled as long as stored objects are readable."
  type        = string
  nullable    = false
  validation {
    condition     = can(regex("^arn:aws:kms:${var.scope.region}:${var.scope.account_id}:key/[0-9a-f-]{36}$", var.kms_key_arn))
    error_message = "kms_key_arn must be a key ARN of the same account and Region."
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

variable "retention_days" {
  description = "Days until the lake expires an object. Object Lock is not possible in the lake; the locked copy of the audit log stays in the audit bucket."
  type        = number
  default     = 400
  nullable    = false
  validation {
    condition     = var.retention_days >= (var.scope.environment == "prod" ? 365 : 90) && var.retention_days <= 2557 && floor(var.retention_days) == var.retention_days
    error_message = "Keep 365 to 2557 days in PROD and at least 90 days elsewhere."
  }
}

variable "sources" {
  description = "Native sources. Flow, DNS, web, audit and Kubernetes logs are needed to follow one session across services. The lake accepts audit management events only from an organization trail."
  type        = set(string)
  default     = ["CLOUD_TRAIL_MGMT", "EKS_AUDIT", "ROUTE53", "SH_FINDINGS", "VPC_FLOW", "WAF"]
  nullable    = false
  validation {
    condition = length(setsubtract(["ROUTE53", "SH_FINDINGS", "VPC_FLOW"], var.sources)) == 0 && length(setsubtract(var.sources, [
      "CLOUD_TRAIL_MGMT", "EKS_AUDIT", "LAMBDA_EXECUTION", "ROUTE53", "S3_DATA", "SH_FINDINGS", "VPC_FLOW", "WAF"
    ])) == 0
    error_message = "DNS, flow and finding sources are mandatory; further names must be native Security Lake sources."
  }
  validation {
    condition     = contains(var.sources, "CLOUD_TRAIL_MGMT") == (var.organization_trail_arn != null)
    error_message = "CLOUD_TRAIL_MGMT needs an existing organization trail, and an existing organization trail must be collected. Without one, the audit bucket stays the only copy and the limit is recorded."
  }
}

variable "collected_account_ids" {
  description = "Accounts whose logs the lake collects. More than the own account needs the delegated Security Lake administrator."
  type        = set(string)
  nullable    = false
  validation {
    condition     = contains(var.collected_account_ids, var.scope.account_id) && alltrue([for a in var.collected_account_ids : can(regex("^[0-9]{12}$", a))])
    error_message = "Name 12-digit accounts including the own one."
  }
}

variable "organization_trail_arn" {
  description = "Existing multi-Region organization trail with read and write management events (external prerequisite)."
  type        = string
  default     = null
  validation {
    condition     = var.organization_trail_arn == null || can(regex("^arn:aws:cloudtrail:[a-z0-9-]+:[0-9]{12}:trail/[A-Za-z0-9._-]{3,128}$", var.organization_trail_arn))
    error_message = "organization_trail_arn must be a trail ARN."
  }
}
