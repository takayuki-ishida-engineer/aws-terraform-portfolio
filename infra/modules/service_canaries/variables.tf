variable "scope" {
  description = "Owning scope from the context module. Not authentication: the root restricts its provider."
  type        = object({ project = string, environment = string, partition = string, account_id = string, region = string })
  nullable    = false
  validation {
    condition     = var.scope.partition == "aws" && contains(["dev", "stg", "prod"], var.scope.environment) && can(regex("^[a-z]([a-z0-9-]{0,8}[a-z0-9])?$", var.scope.project)) && can(regex("^[0-9]{12}$", var.scope.account_id)) && can(regex("^[a-z]{2}(-[a-z]+)+-[0-9]$", var.scope.region))
    error_message = "scope needs partition aws, environment dev, stg or prod, a project token, a 12-digit account ID and a Region name."
  }
  validation {
    condition     = contains(["ca-central-1", "us-east-1"], var.scope.region)
    error_message = "Only Regions with a reviewed readback of CloudWatch Synthetics are accepted (prerequisite B-04)."
  }
}

variable "enabled" {
  description = "Whether the canaries run. The PROD root passes false until the separate activation step."
  type        = bool
  default     = false
  nullable    = false
}

variable "runtime" {
  description = "Reviewed runtime and the day of its last support review (EXTERNAL INPUT, documented with the runtime versions)."
  type        = object({ version = string, review_before = string })
  nullable    = false
  validation {
    condition     = can(regex("^syn-nodejs-puppeteer-(1[1-9]|[2-9][0-9])[.][0-9]+$", var.runtime.version)) && can(formatdate("YYYY-MM-DD", var.runtime.review_before))
    error_message = "runtime needs a Node.js Puppeteer runtime from version 11.0 on and an RFC 3339 time for the next review."
  }
}

variable "script" {
  description = "Reviewed ZIP with nodejs/node_modules/canary.js: bucket, key and immutable version. CloudWatch Synthetics reads it with the rights of the deployment."
  type        = object({ bucket_name = string, key = string, version_id = string })
  nullable    = false
  validation {
    condition     = endswith(var.script.key, ".zip") && length(var.script.version_id) >= 1 && var.script.version_id != "null"
    error_message = "script needs a ZIP with an exact object version."
  }
}

variable "results" {
  description = "Bucket of the results (storage root, purpose canary) and its logs-domain key."
  type        = object({ bucket_name = string, key_arn = string })
  nullable    = false
  validation {
    condition     = var.results.bucket_name == "${var.scope.project}-${var.scope.environment}-s3-canary" && can(regex("^arn:aws:kms:${var.scope.region}:${var.scope.account_id}:key/[0-9a-f-]{36}$", var.results.key_arn))
    error_message = "results must be the canary bucket of the same project and environment with a key of the same account and Region."
  }
}

variable "canaries" {
  description = "Checks by short name: public HTTPS address without query and the interval in minutes."
  type        = map(object({ endpoint = string, minutes = optional(number, 5) }))
  nullable    = false
  validation {
    condition = length(var.canaries) >= 1 && alltrue([for name, c in var.canaries : (
      can(regex("^[a-z][a-z0-9-]{1,9}$", name)) && can(regex("^https://[a-z0-9-]+([.][a-z0-9-]+)+(/[A-Za-z0-9._~/-]*)?$", c.endpoint)) && contains([1, 5, 10, 15, 30], c.minutes)
    )])
    error_message = "canaries need short names, HTTPS addresses without port, query or credentials and an interval of 1, 5, 10, 15 or 30 minutes."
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

variable "topic_arn" {
  description = "Operations topic."
  type        = string
  nullable    = false
  validation {
    condition     = can(regex("^arn:aws:sns:${var.scope.region}:${var.scope.account_id}:${var.scope.project}-${var.scope.environment}-[a-z0-9-]+$", var.topic_arn))
    error_message = "topic_arn must be a topic of the same project and environment."
  }
}
