variable "scope" {
  description = "Parent Security Lake scope in the current AWS catalog."
  type = object({
    project     = string
    environment = string
    partition   = string
    account_id  = string
    region      = string
  })
  nullable = false
  validation {
    condition = try(
      can(regex("^[a-z]([a-z0-9-]{0,8}[a-z0-9])?$", var.scope.project)) &&
      !can(regex("aws|amazon|cognito", var.scope.project)) &&
      contains(["dev", "stg", "prod"], var.scope.environment) &&
      var.scope.partition == "aws" && can(regex("^[0-9]{12}$", var.scope.account_id)) &&
      var.scope.region == "ca-central-1", false
    )
    error_message = "Supply a catalog project, environment and commercial AWS account in ca-central-1."
  }
}

variable "configuration" {
  description = "Explicit S3 reader trust and source subset. Null creates no subscriber or notification."
  type = object({
    vendor                = string
    data_lake_arn         = string
    subscriber_account_id = string
    external_id           = string
    source_names          = set(string)
  })
  default = null
  validation {
    condition = var.configuration == null ? true : try(
      contains(["elastic_security", "splunk_enterprise_security"], var.configuration.vendor) &&
      can(regex("^arn:aws:securitylake:${var.scope.region}:${var.scope.account_id}:data-lake/[^*?[:space:][:cntrl:]]+$", var.configuration.data_lake_arn)) &&
      can(regex("^[0-9]{12}$", var.configuration.subscriber_account_id)) &&
      length(var.configuration.external_id) >= 2 && length(var.configuration.external_id) <= 1224 &&
      can(regex("^[A-Za-z0-9_+=,.@:/-]+$", var.configuration.external_id)) &&
      length(var.configuration.source_names) > 0 && alltrue([
        for name in var.configuration.source_names :
        contains(["CLOUD_TRAIL_MGMT", "VPC_FLOW", "ROUTE53", "SH_FINDINGS"], name)
      ]), false
    )
    error_message = "Supply a supported SQS vendor, scoped lake ARN, reader account, STS External ID and explicit standard source subset."
  }
}
