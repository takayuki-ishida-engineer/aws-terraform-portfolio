variable "expected_scope" {
  description = "Caller contract for the owning root (environment, partition, Region, account). Not authentication: the root restricts its provider."
  type = object({
    environment = string
    partition   = string
    region      = string
    account_id  = string
  })
  validation {
    condition     = contains(["dev", "stg", "prod"], var.expected_scope.environment) && var.expected_scope.partition == "aws" && can(regex("^[a-z]{2}(-[a-z]+)+-[0-9]$", var.expected_scope.region)) && can(regex("^[0-9]{12}$", var.expected_scope.account_id))
    error_message = "expected_scope needs environment dev|stg|prod, partition aws, a Region name and a 12-digit account ID."
  }
}

variable "name_prefix" {
  description = "<project>-<env> prefix (docs/deployment-configuration.md section 4). Bucket names are <name_prefix>-s3-<purpose>; globally unique names get no uniqueness suffix."
  type        = string
  validation {
    condition     = can(regex("^[a-z][a-z0-9-]{1,30}-(dev|stg|prod)$", var.name_prefix))
    error_message = "name_prefix must be <project>-<env> in lowercase with hyphens."
  }
}

variable "buckets" {
  description = <<-EOT
    Customer-managed buckets keyed by purpose (lowercase, hyphens). One bucket per purpose:
    separate buckets keep writer and reader principals, lifecycle and Object Lock apart,
    which prefix-level IAM inside one bucket does not do reliably.

    encryption: "kms" (default; kms_key_arn required, S3 Bucket Key on) or "s3" (SSE-S3).
    SSE-S3 is accepted only for a bucket that receives S3 server access logs, because the
    logging service cannot write to a bucket whose default encryption is SSE-KMS
    (docs.aws.amazon.com/AmazonS3/latest/userguide/enable-server-access-logging.html).

    service_writers: AWS service principals that deliver objects (cloudtrail, config,
    access_logs). Each statement is limited to this account with aws:SourceAccount and,
    where given, aws:SourceArn.

    readers / writers: IAM role ARNs granted object read or write through the bucket policy
    in addition to their identity policies (both must allow). Same account only.

    backup_tier: optional AWS Backup tier tag (backup=<tier>) selected by the backup
    root's backup_protection plans. AWS Backup for S3 requires versioning, so a tier
    needs versioning on. The backup service role reads through its identity policy
    (AWSBackupServiceRolePolicyForS3Backup) and needs a grant in the bucket key policy.
  EOT
  type = map(object({
    encryption         = optional(string, "kms")
    kms_key_arn        = optional(string)
    versioning         = optional(bool, true)
    eventbridge        = optional(bool, false)
    access_log_purpose = optional(string)
    object_lock = optional(object({
      mode = string
      days = number
    }))
    lifecycle = optional(object({
      noncurrent_days            = optional(number, 90)
      abort_multipart_days       = optional(number, 7)
      expiration_days            = optional(number)
      transition_ia_days         = optional(number)
      transition_glacier_ir_days = optional(number)
    }), {})
    service_writers = optional(list(object({
      service     = string
      prefix      = optional(string, "")
      source_arns = optional(list(string), [])
    })), [])
    readers     = optional(set(string), [])
    writers     = optional(set(string), [])
    backup_tier = optional(string)
  }))

  validation {
    condition     = alltrue([for k, _ in var.buckets : can(regex("^[a-z][a-z0-9-]{1,22}[a-z0-9]$", k))])
    error_message = "Bucket purposes are 3-24 lowercase letters, digits or hyphens."
  }
  validation {
    condition     = alltrue([for k, b in var.buckets : contains(["kms", "s3"], b.encryption)])
    error_message = "encryption must be kms or s3."
  }
  validation {
    condition = alltrue([for k, b in var.buckets : b.encryption != "kms" || (
      b.kms_key_arn != null && can(regex("^arn:aws:kms:${var.expected_scope.region}:${var.expected_scope.account_id}:key/[0-9a-f-]{36}$", b.kms_key_arn))
    )])
    error_message = "A kms bucket needs a same-account, same-Region customer managed key ARN (no alias, no wildcard)."
  }
  validation {
    condition = alltrue([for k, b in var.buckets : b.encryption != "s3" || (
      b.kms_key_arn == null && length([for w in b.service_writers : w if w.service == "access_logs"]) > 0
    )])
    error_message = "SSE-S3 is allowed only for a bucket that receives S3 server access logs (service_writers access_logs) and must not name a KMS key."
  }
  validation {
    condition     = alltrue([for k, b in var.buckets : b.object_lock == null || (try(contains(["GOVERNANCE", "COMPLIANCE"], b.object_lock.mode), false) && try(b.object_lock.days >= 1 && b.object_lock.days <= 3650, false) && b.versioning)])
    error_message = "object_lock needs mode GOVERNANCE or COMPLIANCE, 1-3650 days and versioning on."
  }
  validation {
    condition     = alltrue(flatten([for k, b in var.buckets : [for w in b.service_writers : contains(["cloudtrail", "config", "access_logs"], w.service)]]))
    error_message = "service_writers.service must be cloudtrail, config or access_logs."
  }
  validation {
    condition     = alltrue(flatten([for k, b in var.buckets : [for r in setunion(b.readers, b.writers) : can(regex("^arn:aws:iam::${var.expected_scope.account_id}:role/[A-Za-z0-9+=,.@_/-]+$", r))]]))
    error_message = "readers and writers must be IAM role ARNs in this account (no wildcard)."
  }
  validation {
    condition     = alltrue([for k, b in var.buckets : b.access_log_purpose == null || (contains(keys(var.buckets), coalesce(b.access_log_purpose, "-")) && b.access_log_purpose != k)])
    error_message = "access_log_purpose must name another bucket in this map."
  }
  validation {
    condition     = alltrue([for k, b in var.buckets : b.backup_tier == null || (can(regex("^[a-z]{3,16}$", coalesce(b.backup_tier, "-"))) && b.versioning)])
    error_message = "backup_tier must be a short lowercase tier name and needs versioning on (AWS Backup for S3 requires versioning)."
  }
  validation {
    condition     = alltrue([for k, b in var.buckets : !b.versioning || try(b.lifecycle.noncurrent_days >= 1, true)])
    error_message = "lifecycle.noncurrent_days must be at least 1 day."
  }
}
