variable "name_prefix" {
  description = "Required <project>-<env> prefix. The role is <name_prefix>-role-<purpose>."
  type        = string
  nullable    = false
  validation {
    condition     = can(regex("^[a-z][a-z0-9-]{0,18}[a-z0-9]$", var.name_prefix))
    error_message = "name_prefix must be 2-20 lowercase letters, digits or hyphens."
  }
}

variable "purpose" {
  description = "Required short purpose token naming the vendor integration (for example datadog, newrelic, splunkobs, dynatrace, sumologic)."
  type        = string
  nullable    = false
  validation {
    condition     = can(regex("^[a-z][a-z0-9]{1,15}$", var.purpose))
    error_message = "purpose must be 2-16 lowercase letters or digits."
  }
}

variable "vendor" {
  description = "Required trusted vendor principal. principal_arns are the vendor's AWS principals as the vendor documents them (account root or role ARN); external_id is the vendor-issued external ID (sts:ExternalId, never optional). Both are vendor or account inputs, never invented here."
  type = object({
    principal_arns = set(string)
    external_id    = string
  })
  nullable = false
  validation {
    condition     = length(var.vendor.principal_arns) >= 1 && alltrue([for a in var.vendor.principal_arns : can(regex("^arn:aws:iam::[0-9]{12}:(root|role/[A-Za-z0-9+=,.@_/-]{1,512})$", a))])
    error_message = "principal_arns must be commercial-partition IAM account root or role ARNs."
  }
  validation {
    condition     = length(var.vendor.external_id) >= 2 && length(var.vendor.external_id) <= 1224 && can(regex("^[A-Za-z0-9+=,.@:/_-]+$", var.vendor.external_id))
    error_message = "external_id must be 2-1224 characters of the documented sts:ExternalId alphabet."
  }
}

variable "read_actions" {
  description = "Required IAM actions the vendor needs (from the vendor's documented policy or the vendor provider's permission data source). Write, delete, IAM-changing and data-plane read actions are refused."
  type        = set(string)
  nullable    = false
  validation {
    condition     = length(var.read_actions) >= 1 && alltrue([for a in var.read_actions : can(regex("^[a-z0-9-]+:(Describe|Get|List|BatchGet|Select|Lookup|Search|Query|View)[A-Za-z0-9*]*$", a)) || contains(["apigateway:GET", "tag:GetResources", "tag:GetTagKeys", "tag:GetTagValues"], a)])
    error_message = "read_actions must be read-only (Describe*, Get*, List*, BatchGet*, Select*, Lookup*, Search*, Query*, View*) or apigateway:GET."
  }
  validation {
    condition     = alltrue([for a in var.read_actions : !can(regex("^(iam|sts|organizations|kms):(Create|Put|Update|Delete|Attach|Detach|Pass|Assume)", a)) && a != "*" && !can(regex("^[a-z0-9-]+:\\*$", a))])
    error_message = "read_actions must not grant whole-service wildcards or identity changes."
  }
}

variable "s3_read" {
  description = "Optional S3 log sources the vendor collects from (for example the CloudTrail bucket for a Sumo Logic CloudTrail source). Object reads are allowed only on these buckets and prefixes, with KMS decrypt only through S3."
  type = object({
    bucket_arns  = set(string)
    prefixes     = set(string)
    kms_key_arns = optional(set(string), [])
    region       = string
  })
  default = null
  validation {
    condition     = var.s3_read == null || (length(try(var.s3_read.bucket_arns, [])) >= 1 && alltrue([for b in try(var.s3_read.bucket_arns, []) : can(regex("^arn:aws:s3:::[a-z0-9][a-z0-9.-]{1,61}[a-z0-9]$", b))]) && alltrue([for k in try(var.s3_read.kms_key_arns, []) : can(regex("^arn:aws:kms:[a-z0-9-]+:[0-9]{12}:key/[a-f0-9-]{36}$", k))]))
    error_message = "s3_read needs bucket ARNs (no wildcards) and KMS key ARNs (not aliases)."
  }
  validation {
    condition = var.s3_read == null ? true : try(
      length(var.s3_read.prefixes) > 0 && alltrue([
        for prefix in var.s3_read.prefixes : can(regex("^[^*?]+/\\*$", prefix))
      ]), false
    )
    error_message = "s3_read requires explicit nonempty prefixes ending in /* with no other wildcards."
  }
}

variable "permissions_boundary_arn" {
  description = "Optional permissions boundary policy ARN required by the account baseline."
  type        = string
  default     = null
}

variable "tags" {
  description = "Additional tags. project, env and managed come from the root provider default_tags."
  type        = map(string)
  default     = {}
}
