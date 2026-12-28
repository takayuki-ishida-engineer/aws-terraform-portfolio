variable "scope" {
  description = "Owning scope from the context module. Not authentication: the root restricts its provider."
  type        = object({ project = string, environment = string, partition = string, account_id = string, region = string })
  nullable    = false
  validation {
    condition     = var.scope.partition == "aws" && contains(["dev", "stg", "prod"], var.scope.environment) && can(regex("^[a-z]([a-z0-9-]{0,8}[a-z0-9])?$", var.scope.project)) && can(regex("^[0-9]{12}$", var.scope.account_id)) && can(regex("^[a-z]{2}(-[a-z]+)+-[0-9]$", var.scope.region))
    error_message = "scope needs partition aws, environment dev, stg or prod, a project token, a 12-digit account ID and a Region name."
  }
}

variable "artifact" {
  description = "Reviewed ZIP of the functions without their tests: bucket, key and immutable object version."
  type        = object({ s3_bucket = string, s3_key = string, s3_object_version = string })
  nullable    = false
}

variable "log_key_arn" {
  description = "Logs-domain key of the function log groups."
  type        = string
  nullable    = false
  validation {
    condition     = can(regex("^arn:aws:kms:${var.scope.region}:${var.scope.account_id}:key/[0-9a-f-]{36}$", var.log_key_arn))
    error_message = "log_key_arn must be a key ARN of the same account and Region."
  }
}

variable "functions" {
  description = "Functions by short duty name, which is also the end of the role name. statements is the JSON list of the policy statements; every statement gives its actions as a list."
  type = map(object({
    name                 = string
    description          = string
    handler              = string
    statements           = string
    environment          = map(string)
    timeout              = optional(number, 60)
    memory_size          = optional(number, 256)
    reserved_concurrency = optional(number)
  }))
  nullable = false
  validation {
    condition     = length(var.functions) >= 1 && alltrue([for k, f in var.functions : can(regex("^[a-z][a-z0-9-]{1,20}$", k)) && startswith(f.name, "${var.scope.project}-${var.scope.environment}-lambda-")])
    error_message = "functions needs short duty names and function names of the same project and environment."
  }
  validation {
    condition = try(alltrue(flatten([for f in values(var.functions) : [for s in jsondecode(f.statements) :
      s.Effect == "Deny" || alltrue([for a in s.Action : can(regex("^[a-z0-9-]+:[A-Za-z]+[*]?$", a))])
    ]])), false)
    error_message = "A statement of a protected function names its actions; a complete service or everything is refused."
  }
}
