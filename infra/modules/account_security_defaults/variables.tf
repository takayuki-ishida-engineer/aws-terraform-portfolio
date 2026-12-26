variable "scope" {
  description = "Owning scope from the context module. Not authentication: the root restricts its provider."
  type        = object({ project = string, environment = string, partition = string, account_id = string, region = string })
  nullable    = false
  validation {
    condition     = var.scope.partition == "aws" && contains(["dev", "stg", "prod"], var.scope.environment) && can(regex("^[a-z]([a-z0-9-]{0,8}[a-z0-9])?$", var.scope.project)) && can(regex("^[0-9]{12}$", var.scope.account_id)) && can(regex("^[a-z]{2}(-[a-z]+)+-[0-9]$", var.scope.region))
    error_message = "scope needs partition aws, environment dev, stg or prod, a project token, a 12-digit account ID and a Region name."
  }
}

variable "ebs_key_arn" {
  description = "Data-domain key for volumes that name no key. Its key policy must allow use through Amazon EC2 and grants for the Auto Scaling service-linked role."
  type        = string
  nullable    = false
  validation {
    condition     = can(regex("^arn:aws:kms:${var.scope.region}:${var.scope.account_id}:key/[0-9a-f-]{36}$", var.ebs_key_arn))
    error_message = "ebs_key_arn must be a key ARN of the same account and Region."
  }
}
