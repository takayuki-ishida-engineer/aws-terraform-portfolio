variable "scope" {
  description = "Owning scope from the context module. Not authentication: the root restricts its provider."
  type        = object({ project = string, environment = string, partition = string, account_id = string, region = string })
  nullable    = false
  validation {
    condition     = var.scope.partition == "aws" && contains(["dev", "stg", "prod"], var.scope.environment) && can(regex("^[a-z]([a-z0-9-]{0,8}[a-z0-9])?$", var.scope.project)) && can(regex("^[0-9]{12}$", var.scope.account_id)) && can(regex("^[a-z]{2}(-[a-z]+)+-[0-9]$", var.scope.region))
    error_message = "scope needs partition aws, environment dev, stg or prod, a project token, a 12-digit account ID and a Region name."
  }
}

variable "grafana_host" {
  description = "Private host name of Grafana (EXTERNAL INPUT). Only its sign-in address may receive a code."
  type        = string
  nullable    = false
  validation {
    condition     = can(regex("^[a-z0-9-]+([.][a-z0-9-]+)+$", var.grafana_host))
    error_message = "grafana_host must be a host name without scheme, port or path."
  }
}

variable "domain_prefix" {
  description = "Prefix of the sign-in domain of Cognito, unique in the Region (EXTERNAL INPUT)."
  type        = string
  nullable    = false
  validation {
    condition     = can(regex("^[a-z0-9][a-z0-9-]{3,61}[a-z0-9]$", var.domain_prefix)) && length(regexall("aws|amazon|cognito", var.domain_prefix)) == 0
    error_message = "domain_prefix needs 5 to 63 lowercase letters, digits or hyphens and none of the reserved words."
  }
}
