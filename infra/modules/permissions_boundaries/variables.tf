variable "scope" {
  description = "Owning scope from the context module. Not authentication: the root restricts its provider."
  type        = object({ project = string, environment = string, partition = string, account_id = string, region = string })
  nullable    = false
  validation {
    condition     = var.scope.partition == "aws" && contains(["dev", "stg", "prod"], var.scope.environment) && can(regex("^[a-z]([a-z0-9-]{0,8}[a-z0-9])?$", var.scope.project)) && can(regex("^[0-9]{12}$", var.scope.account_id)) && can(regex("^[a-z]{2}(-[a-z]+)+-[0-9]$", var.scope.region))
    error_message = "scope needs partition aws, environment dev, stg or prod, a project token, a 12-digit account ID and a Region name."
  }
}

variable "network" {
  description = "Workload VPC and the public addresses of its NAT gateways (network root outputs vpc_id and nat_eips_by_az). Every other origin of a workload credential is refused."
  type        = object({ vpc_id = string, nat_public_ips = set(string) })
  nullable    = false
  validation {
    condition     = can(regex("^vpc-([0-9a-f]{8}|[0-9a-f]{17})$", var.network.vpc_id)) && length(var.network.nat_public_ips) >= 1 && alltrue([for ip in var.network.nat_public_ips : can(cidrnetmask("${ip}/32")) && !startswith(ip, "10.") && ip != "0.0.0.0"])
    error_message = "network needs a VPC ID and at least one public IPv4 address of a NAT gateway."
  }
}

variable "passable_role_arns" {
  description = "Exact roles that a bounded role may pass, for example the EMR Serverless job role by the MWAA execution role. Empty forbids every PassRole."
  type        = set(string)
  default     = []
  nullable    = false
  validation {
    condition     = length(var.passable_role_arns) <= 10 && alltrue([for a in var.passable_role_arns : can(regex("^arn:aws:iam::${var.scope.account_id}:role/[A-Za-z0-9+=,.@_/-]{3,}$", a)) && !strcontains(a, "*")])
    error_message = "passable_role_arns accepts up to ten exact role ARNs of this account."
  }
}
