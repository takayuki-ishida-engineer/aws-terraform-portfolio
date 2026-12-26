variable "expected_scope" {
  type     = object({ project = string, environment = string, partition = string, region = string, account_id = string })
  nullable = false
  validation {
    condition = try(
      can(regex("^[a-z]([a-z0-9-]{0,8}[a-z0-9])?$", var.expected_scope.project)) &&
      !can(regex("aws|amazon|cognito", var.expected_scope.project)) &&
      contains(["dev", "stg", "prod"], var.expected_scope.environment) &&
      var.expected_scope.partition == "aws" && var.expected_scope.region == "ca-central-1" &&
      can(regex("^[0-9]{12}$", var.expected_scope.account_id)) && var.expected_scope.account_id != "000000000000", false
    )
    error_message = "Require the catalog project, environment and explicit non-placeholder AWS account in ca-central-1."
  }
}

variable "cluster_name" {
  type     = string
  nullable = false
  validation {
    condition     = try(var.cluster_name == "${var.expected_scope.project}-${var.expected_scope.environment}-eks", false)
    error_message = "Require the EKS cluster in the expected project and environment."
  }
}

variable "snapshot" {
  type = object({
    oidc_provider_arn = string
    bucket_arn        = string
    encryption_mode   = string
    kms_key_arn       = optional(string)
  })
  nullable = false
  validation {
    condition     = can(regex("^arn:aws:iam::${var.expected_scope.account_id}:oidc-provider/oidc[.]eks[.]ca-central-1[.]amazonaws[.]com/id/[A-Za-z0-9]+$", var.snapshot.oidc_provider_arn))
    error_message = "Require the same-account regional EKS OIDC provider ARN."
  }
  validation {
    condition = try(
      can(regex("^arn:aws:s3:::[a-z0-9][a-z0-9.-]{1,61}[a-z0-9]$", var.snapshot.bucket_arn)) &&
      !can(regex("([.][.]|[.]-|-[.]|:::(xn--|sthree-|amzn_s3_demo_|[0-9]+[.][0-9]+[.][0-9]+[.][0-9]+$)|(-s3alias|--ol-s3|[.]mrap|--x-s3|--table-s3|-an)$)", var.snapshot.bucket_arn)), false
    )
    error_message = "Require a DNS-compatible, nonreserved S3 snapshot bucket ARN without a path."
  }
  validation {
    condition = try(
      var.snapshot.encryption_mode == "sse_s3" ? var.snapshot.kms_key_arn == null : (
        var.snapshot.encryption_mode == "sse_kms" &&
        can(regex("^arn:aws:kms:ca-central-1:${var.expected_scope.account_id}:key/[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$", var.snapshot.kms_key_arn))
      ), false
    )
    error_message = "Require sse_s3 without a key or sse_kms with an exact scoped KMS key ARN."
  }
}

variable "security_lake_agent" {
  type = object({
    subscriber_role_arn = string
    external_id         = string
  })
  default = null
  validation {
    condition = var.security_lake_agent == null ? true : try(
      can(regex("^arn:aws:iam::${var.expected_scope.account_id}:role/([A-Za-z0-9_+=,.@-]+/)*[A-Za-z0-9_+=,.@-]{1,64}$", var.security_lake_agent.subscriber_role_arn)) &&
      !can(regex("/[.]{1,2}(/|$)", var.security_lake_agent.subscriber_role_arn)) &&
      length(var.security_lake_agent.subscriber_role_arn) <= 2048 &&
      length(var.security_lake_agent.external_id) >= 2 && length(var.security_lake_agent.external_id) <= 1224 &&
      can(regex("^[A-Za-z0-9_+=,.@:/-]+$", var.security_lake_agent.external_id)), false
    )
    error_message = "Require a scoped subscriber role ARN and explicit valid subscriber ExternalId."
  }
}

variable "tags" {
  type     = map(string)
  default  = {}
  nullable = false
}

variable "permissions_boundary_arn" {
  description = "Permissions boundary of both Pod roles (class workload of the permissions_boundaries module). Null keeps the role without a ceiling."
  type        = string
  default     = null
  validation {
    condition     = var.permissions_boundary_arn == null ? true : can(regex("^arn:aws:iam::[0-9]{12}:policy/[A-Za-z0-9+=,.@_/-]+$", var.permissions_boundary_arn))
    error_message = "permissions_boundary_arn must be a customer managed policy ARN."
  }
}
