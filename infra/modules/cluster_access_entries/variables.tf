variable "scope" {
  description = "Owning scope from the context module. Not authentication: the root restricts its provider."
  type        = object({ project = string, environment = string, partition = string, account_id = string, region = string })
  nullable    = false
  validation {
    condition     = var.scope.partition == "aws" && contains(["dev", "stg", "prod"], var.scope.environment) && can(regex("^[a-z]([a-z0-9-]{0,8}[a-z0-9])?$", var.scope.project)) && can(regex("^[0-9]{12}$", var.scope.account_id)) && can(regex("^[a-z]{2}(-[a-z]+)+-[0-9]$", var.scope.region))
    error_message = "scope needs partition aws, environment dev, stg or prod, a project token, a 12-digit account ID and a Region name."
  }
}

variable "cluster_name" {
  description = "Cluster of the platform root."
  type        = string
  nullable    = false
  validation {
    condition     = var.cluster_name == "${var.scope.project}-${var.scope.environment}-eks"
    error_message = "cluster_name must be the cluster of the same project and environment."
  }
}

variable "forbidden_principal_arns" {
  description = "Principals with their own entry: the role of the Argo CD capability, the node roles and the bootstrap role."
  type        = set(string)
  nullable    = false
  validation {
    condition     = length(var.forbidden_principal_arns) >= 1
    error_message = "Name at least the Argo CD role."
  }
}

variable "entries" {
  description = "IAM role by purpose: mwaa-dbt, responder, auditor."
  type        = map(string)
  nullable    = false
  validation {
    condition     = length(setsubtract(keys(var.entries), ["mwaa-dbt", "responder", "auditor"])) == 0 && length(distinct(values(var.entries))) == length(var.entries)
    error_message = "entries accepts mwaa-dbt, responder and auditor, each with its own role."
  }
  validation {
    condition     = alltrue([for arn in values(var.entries) : can(regex("^arn:aws:iam::${var.scope.account_id}:role/[A-Za-z0-9+=,.@_/-]+$", arn)) && !contains(var.forbidden_principal_arns, arn)])
    error_message = "Every entry is a role of this account that has no other entry."
  }
}
