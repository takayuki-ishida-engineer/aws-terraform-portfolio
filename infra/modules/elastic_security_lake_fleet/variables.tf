variable "scope" {
  description = "Fleet subscriber scope in the current AWS catalog."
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
  description = "Non-secret subscriber and dedicated Fleet bindings."
  type = object({
    subscriber_id        = string
    subscriber_arn       = string
    role_arn             = string
    external_id          = string
    sqs_arn              = string
    sqs_url              = string
    source_names         = set(string)
    fleet_server_host_id = string
    data_output_id       = string
  })
  nullable = false

  validation {
    condition = try(
      can(regex("^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$", var.configuration.subscriber_id)) &&
      var.configuration.subscriber_arn == "arn:aws:securitylake:${var.scope.region}:${var.scope.account_id}:subscriber/${var.configuration.subscriber_id}" &&
      can(regex("^arn:aws:iam::${var.scope.account_id}:role/([A-Za-z0-9+=,.@_-]+/)*[A-Za-z0-9+=,.@_-]{1,64}$", var.configuration.role_arn)) &&
      length(var.configuration.external_id) >= 2 && length(var.configuration.external_id) <= 1224 &&
      can(regex("^[A-Za-z0-9_+=,.@:/-]+$", var.configuration.external_id)), false
    )
    error_message = "Require a scoped subscriber UUID and ARN, reader role and explicit STS External ID."
  }

  validation {
    condition = try(
      can(regex("^arn:aws:sqs:${var.scope.region}:${var.scope.account_id}:([A-Za-z0-9_-]{1,80}|[A-Za-z0-9_-]{1,75}[.]fifo)$", var.configuration.sqs_arn)) &&
      var.configuration.sqs_url == "https://sqs.${var.scope.region}.amazonaws.com/${var.scope.account_id}/${split(":", var.configuration.sqs_arn)[5]}", false
    )
    error_message = "Queue ARN and regional HTTPS URL must identify the same in-scope queue."
  }

  validation {
    condition = try(
      contains(var.configuration.source_names, "CLOUD_TRAIL_MGMT") &&
      alltrue([for n in var.configuration.source_names : contains(["CLOUD_TRAIL_MGMT", "VPC_FLOW", "ROUTE53", "SH_FINDINGS"], n)]), false
    )
    error_message = "Select standard version 2.0 sources including CloudTrail management events."
  }

  validation {
    condition = alltrue([for id in [var.configuration.fleet_server_host_id, var.configuration.data_output_id] : try(
      can(regex("^[A-Za-z0-9._-]{1,255}$", id)) && !strcontains(id, "..") &&
      !contains([".", "_all", "_any", "_default", "default", "fleet-default-output", "fleet-default-fleet-server-host"], lower(id)), false
    )])
    error_message = "Supply explicit dedicated Fleet host and output IDs."
  }
}
