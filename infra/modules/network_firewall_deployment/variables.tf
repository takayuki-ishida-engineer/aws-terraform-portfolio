variable "scope" {
  description = "Owning scope from the context module. Not authentication: the root restricts its provider."
  type        = object({ project = string, environment = string, partition = string, account_id = string, region = string })
  nullable    = false
  validation {
    condition     = var.scope.partition == "aws" && contains(["dev", "stg", "prod"], var.scope.environment) && can(regex("^[a-z]([a-z0-9-]{0,8}[a-z0-9])?$", var.scope.project)) && can(regex("^[0-9]{12}$", var.scope.account_id)) && can(regex("^[a-z]{2}(-[a-z]+)+-[0-9]$", var.scope.region))
    error_message = "scope needs partition aws, environment dev, stg or prod, a project token, a 12-digit account ID and a Region name."
  }
}

variable "vpc_id" {
  description = "VPC of the protected private subnets."
  type        = string
  nullable    = false
  validation {
    condition     = can(regex("^vpc-([0-9a-f]{8}|[0-9a-f]{17})$", var.vpc_id))
    error_message = "vpc_id must be a VPC ID."
  }
}

variable "firewall_subnet_ids_by_az" {
  description = "One dedicated firewall subnet per Availability Zone (network root output firewall_subnet_ids_by_az). STG and PROD need two or more AZs."
  type        = map(string)
  nullable    = false
  validation {
    condition = (
      length(var.firewall_subnet_ids_by_az) >= (var.scope.environment == "dev" ? 1 : 2) &&
      length(distinct(values(var.firewall_subnet_ids_by_az))) == length(var.firewall_subnet_ids_by_az) &&
      alltrue([for az, id in var.firewall_subnet_ids_by_az : startswith(az, var.scope.region) && can(regex("^subnet-([0-9a-f]{8}|[0-9a-f]{17})$", id))])
    )
    error_message = "Provide one distinct subnet ID per AZ of the scope Region, at least two AZs outside DEV."
  }
}

variable "firewall_policy_arn" {
  description = "Strict-order policy of the network_firewall_policy module in the same scope."
  type        = string
  nullable    = false
  validation {
    condition     = can(regex("^arn:aws:network-firewall:${var.scope.region}:${var.scope.account_id}:firewall-policy/[A-Za-z0-9-]{1,128}$", var.firewall_policy_arn))
    error_message = "firewall_policy_arn must be a firewall policy of the same account and Region."
  }
}

variable "kms_key_arn" {
  description = "Optional customer managed key of the firewall. Null keeps the AWS owned key."
  type        = string
  default     = null
  validation {
    condition     = var.kms_key_arn == null || can(regex("^arn:aws:kms:${var.scope.region}:${var.scope.account_id}:key/[0-9a-f-]{36}$", var.kms_key_arn))
    error_message = "kms_key_arn must be null or a key ARN of the same account and Region."
  }
}

variable "logs" {
  description = "Alert and flow log groups: finite retention and the logs-domain key."
  type        = object({ retention_in_days = optional(number, 400), kms_key_arn = optional(string) })
  default     = {}
  nullable    = false
  validation {
    condition     = var.scope.environment == "dev" || (var.logs.retention_in_days >= 90 && var.logs.kms_key_arn != null)
    error_message = "STG and PROD firewall logs need at least 90 days of retention and a customer managed logs key."
  }
}
