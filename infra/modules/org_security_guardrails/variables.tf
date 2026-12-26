variable "scope" {
  description = "Scope of the State that owns the organization policies: the management account or a delegated administrator for policies. Not authentication: the root restricts its provider."
  type        = object({ project = string, environment = string, partition = string, account_id = string, region = string })
  nullable    = false
  validation {
    condition     = var.scope.partition == "aws" && can(regex("^[a-z]([a-z0-9-]{0,8}[a-z0-9])?$", var.scope.project)) && can(regex("^[0-9]{12}$", var.scope.account_id))
    error_message = "scope needs partition aws, a project token and a 12-digit account ID."
  }
}

variable "organization_id" {
  description = "Organization that owns the workload accounts."
  type        = string
  nullable    = false
  validation {
    condition     = can(regex("^o-[a-z0-9]{10,32}$", var.organization_id))
    error_message = "organization_id must be an organization ID (o-...)."
  }
}

variable "approved_regions" {
  description = "Home Region plus us-east-1, where CloudFront, its certificates, web ACL and log delivery live."
  type        = set(string)
  default     = ["ca-central-1", "us-east-1"]
  nullable    = false
  validation {
    condition     = contains(var.approved_regions, "us-east-1") && length(var.approved_regions) >= 2 && length(var.approved_regions) <= 3 && alltrue([for r in var.approved_regions : can(regex("^[a-z]{2}(-[a-z]+)+-[0-9]$", r))])
    error_message = "approved_regions needs us-east-1 and one or two workload Regions."
  }
}

variable "unused_services" {
  description = "Service prefixes that the design does not use. The AI services stay here until a design decision needs one of them; then invocation logging and a budget come first."
  type        = set(string)
  default     = ["bedrock", "bedrock-agentcore", "sagemaker"]
  nullable    = false
  validation {
    condition     = contains(var.unused_services, "bedrock") && alltrue([for s in var.unused_services : can(regex("^[a-z][a-z0-9-]{1,40}$", s))]) && length(setintersection(var.unused_services, ["iam", "sts", "kms", "s3", "ec2", "logs", "organizations"])) == 0
    error_message = "unused_services needs service prefixes, keeps bedrock until it is designed, and never names a base service."
  }
}

variable "exempt_role_arns" {
  description = "Roles that may still change the protected settings: the deployment role of the platform, the break-glass role and the account factory. Wildcards only in the account field."
  type        = set(string)
  nullable    = false
  validation {
    condition     = length(var.exempt_role_arns) >= 1 && length(var.exempt_role_arns) <= 5 && alltrue([for a in var.exempt_role_arns : can(regex("^arn:aws:iam::([0-9]{12}|\\*):role/[A-Za-z0-9+=,.@_/-]{3,}$", a))])
    error_message = "Name one to five exact role ARNs. Only the account may be a wildcard."
  }
}

variable "target_ids" {
  description = "Organizational units or accounts that receive the policies. Empty creates the policies without any effect. The root is refused, so that the management account and the recovery path stay outside."
  type        = set(string)
  default     = []
  nullable    = false
  validation {
    condition     = alltrue([for t in var.target_ids : can(regex("^(ou-[a-z0-9]{4,32}-[a-z0-9]{8,32}|[0-9]{12})$", t)) && t != var.scope.account_id])
    error_message = "target_ids accepts organizational units and member accounts, never the root or the administrating account."
  }
}
