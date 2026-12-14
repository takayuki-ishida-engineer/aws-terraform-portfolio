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
  description = "<project>-<env> prefix (docs/deployment-configuration.md section 4)."
  type        = string
  validation {
    condition     = can(regex("^[a-z][a-z0-9-]{1,30}-(dev|stg|prod)$", var.name_prefix))
    error_message = "name_prefix must be <project>-<env> in lowercase with hyphens."
  }
}

variable "vault_kms_key_arn" {
  description = "Customer managed KMS key for vault-level encryption where supported (kms root, purpose backup). Its key policy must allow the backup role output by this module."
  type        = string
  validation {
    condition     = can(regex("^arn:aws:kms:${var.expected_scope.region}:${var.expected_scope.account_id}:key/[0-9a-f-]{36}$", var.vault_kms_key_arn))
    error_message = "vault_kms_key_arn must be a same-account, same-Region KMS key ARN (no alias, no wildcard)."
  }
}

variable "topic_kms_key_arn" {
  description = "Customer managed KMS key for the backup alert SNS topic. The AWS managed SNS key cannot be used because EventBridge and AWS Backup must be allowed kms:GenerateDataKey/Decrypt in its key policy."
  type        = string
  validation {
    condition     = can(regex("^arn:aws:kms:${var.expected_scope.region}:${var.expected_scope.account_id}:key/[0-9a-f-]{36}$", var.topic_kms_key_arn))
    error_message = "topic_kms_key_arn must be a same-account, same-Region KMS key ARN."
  }
}

variable "plans" {
  description = <<-EOT
    Backup plans keyed by protection tier (for example standard, pitr). Legacy tag selection uses
    resources tagged backup=<tier> and env=<environment> plus the explicit
    resource_arns (for resources whose tags this root does not own, such as the State
    bucket). Each rule: cron schedule (UTC), retention in days, optional continuous
    backup (point-in-time recovery for supported types such as S3; at most 35 days) and
    start/completion windows in minutes.
  EOT
  type = map(object({
    rules = map(object({
      schedule                  = string
      delete_after_days         = number
      continuous_backup         = optional(bool, false)
      start_window_minutes      = optional(number, 60)
      completion_window_minutes = optional(number, 480)
    }))
    resource_arns     = optional(set(string), [])
    not_resource_arns = optional(set(string), [])
    ebs_tag_selection = optional(bool, false)
    select_by_tag     = optional(bool, true)
  }))
  validation {
    condition     = length(var.plans) > 0 && alltrue([for k, p in var.plans : can(regex("^[a-z][a-z0-9]{1,15}$", k)) && length(p.rules) > 0 && (p.ebs_tag_selection || p.select_by_tag || length(p.resource_arns) > 0)])
    error_message = "plans needs at least one tier (2-16 lowercase letters or digits), each with at least one rule and a tag or explicit selection."
  }
  validation {
    condition = alltrue(flatten([for p in var.plans : [for n, r in p.rules : [
      can(regex("^[a-z][a-z0-9-]{1,30}$", n)),
      can(regex("^cron\\(.+\\)$", r.schedule)),
      alltrue([for v in [r.delete_after_days, r.start_window_minutes, r.completion_window_minutes] : floor(v) == v]),
      r.delete_after_days >= 1,
      !r.continuous_backup || r.delete_after_days <= 35,
      r.start_window_minutes >= 60,
      r.completion_window_minutes >= r.start_window_minutes + 60,
    ]]]))
    error_message = "Each rule needs a lowercase name, a cron() schedule, retention >= 1 day (<= 35 with continuous backup), a start window >= 60 minutes and a completion window at least 60 minutes longer."
  }
  validation {
    condition     = alltrue(flatten([for p in var.plans : [for arn in concat(tolist(p.resource_arns), tolist(p.not_resource_arns)) : can(regex("^arn:aws:[a-z0-9-]+:(${var.expected_scope.region})?:(${var.expected_scope.account_id})?:.+$", arn)) && !can(regex("[*?]", arn))]]))
    error_message = "Explicit resource ARNs must be in the expected account and Region and must not contain wildcards."
  }
  validation {
    condition = try(
      alltrue([for k, p in var.plans : k != "pitr" || alltrue([for r in values(p.rules) : r.continuous_backup])]) &&
      (!anytrue([for p in values(var.plans) : p.ebs_tag_selection]) ? true : (
        can(regex("^[a-z]([a-z0-9-]{0,8}[a-z0-9])?$", var.project_tag)) &&
        var.name_prefix == "${var.project_tag}-${var.expected_scope.environment}" &&
        var.expected_scope.region == "ca-central-1" &&
        alltrue([for k, p in var.plans : !p.select_by_tag && (p.ebs_tag_selection ? (
          k == "ebs" && length(p.resource_arns) + length(p.not_resource_arns) == 0 &&
          alltrue([for r in values(p.rules) : !r.continuous_backup])
        ) : alltrue([for arn in p.resource_arns : !strcontains(arn, ":volume/")]))])
      )), false
    )
    error_message = "Use only continuous PITR rules and isolate dynamic EBS from all tag and explicit volume selections."
  }
}

variable "project_tag" {
  type    = string
  default = null
}

variable "protect_recovery_points" {
  description = "Attach a vault access policy that denies manual deletion and lifecycle shortening of recovery points to every principal except break_glass_principal_arns. Lifecycle expiry by AWS Backup itself is unaffected. Root default: true in STG and PROD."
  type        = bool
  default     = true
}

variable "break_glass_principal_arns" {
  description = "IAM role ARNs exempt from the recovery point deletion deny (an incident break-glass role). Empty means nobody can delete recovery points manually."
  type        = set(string)
  default     = []
  validation {
    condition     = alltrue([for arn in var.break_glass_principal_arns : can(regex("^arn:aws:iam::${var.expected_scope.account_id}:role/[A-Za-z0-9+=,.@_/-]+$", arn))])
    error_message = "break_glass_principal_arns must be IAM role ARNs in the expected account."
  }
}

variable "vault_lock" {
  description = "Optional AWS Backup Vault Lock. Without changeable_for_days the lock is governance mode (removable by privileged principals); with it the lock becomes compliance mode and immutable after the cooling-off period. Adoption needs an Owner decision; null creates nothing."
  type = object({
    min_retention_days  = number
    max_retention_days  = number
    changeable_for_days = optional(number)
  })
  default = null
  validation {
    condition     = var.vault_lock == null || (try(var.vault_lock.min_retention_days, 0) >= 1 && try(var.vault_lock.max_retention_days, 0) >= try(var.vault_lock.min_retention_days, 0) && (try(var.vault_lock.changeable_for_days, null) == null || try(var.vault_lock.changeable_for_days, 0) >= 3))
    error_message = "vault_lock needs 1 <= min_retention_days <= max_retention_days and changeable_for_days >= 3 when set."
  }
}

variable "restore_testing" {
  description = <<-EOT
    Optional AWS Backup restore testing. One plan with a cron schedule; one selection per
    protected resource type (for example RDS, EBS, DynamoDB, S3) choosing recovery points
    of exact resources or legacy resources tagged backup=<tier>. Restored copies exist for validation_window_hours
    and are then deleted by AWS Backup. They incur cost; null creates nothing.
    Allowed types follow the AWS Backup restore testing guide (checked 2026-12-12):
    Aurora, DocumentDB, DynamoDB, EBS, EC2, EFS, FSx, Neptune, RDS, S3. "Redshift" is
    deliberately left out (pass 11): the only Redshift in this portfolio is Redshift
    Serverless, and the guide does not state that restore testing covers Serverless
    namespaces. A selection that could pick its recovery points is refused here; the
    warehouse is restored and rehearsed with the manual runbook R13 in
    docs/preimplementation/backup-recovery.md.
  EOT
  type = object({
    schedule              = string
    selection_window_days = optional(number, 7)
    start_window_hours    = optional(number, 4)
    selections = map(object({
      protected_resource_type    = string
      protected_resource_arns    = optional(set(string), [])
      tier                       = string
      validation_window_hours    = optional(number, 4)
      restore_metadata_overrides = optional(map(string), {})
    }))
  })
  default = null
  validation {
    condition = var.restore_testing == null || (
      can(regex("^cron\\(.+\\)$", try(var.restore_testing.schedule, ""))) &&
      length(try(var.restore_testing.selections, {})) > 0 &&
      alltrue([for k, s in try(var.restore_testing.selections, {}) : can(regex("^[a-z][a-z0-9]{1,15}$", k)) && contains(["Aurora", "DocumentDB", "DynamoDB", "EBS", "EC2", "EFS", "FSx", "Neptune", "RDS", "S3"], s.protected_resource_type) && contains(keys(var.plans), s.tier) && s.validation_window_hours >= 1 && s.validation_window_hours <= 168])
    )
    error_message = "restore_testing needs a cron() schedule and selections keyed by short lowercase names, each naming a supported resource type (Redshift excluded: Serverless uses runbook R13), a tier from plans and a validation window of 1-168 hours."
  }
  validation {
    condition = var.restore_testing == null ? true : try(
      var.restore_testing.selection_window_days >= 1 && var.restore_testing.selection_window_days <= 365 &&
      floor(var.restore_testing.selection_window_days) == var.restore_testing.selection_window_days &&
      var.restore_testing.start_window_hours >= 1 && var.restore_testing.start_window_hours <= 168 &&
      floor(var.restore_testing.start_window_hours) == var.restore_testing.start_window_hours &&
      alltrue([for s in values(var.restore_testing.selections) :
        floor(s.validation_window_hours) == s.validation_window_hours &&
        alltrue([for arn in s.protected_resource_arns :
          contains(var.plans[s.tier].resource_arns, arn) && can(regex({
            RDS = "^arn:aws:rds:${var.expected_scope.region}:${var.expected_scope.account_id}:db:[A-Za-z][A-Za-z0-9-]{0,62}$"
            Aurora = "^arn:aws:rds:${var.expected_scope.region}:${var.expected_scope.account_id}:cluster:[A-Za-z][A-Za-z0-9-]{0,62}$"
            EBS = "^arn:aws:ec2:${var.expected_scope.region}:${var.expected_scope.account_id}:volume/vol-([0-9a-f]{8}|[0-9a-f]{17})$"
            DynamoDB = "^arn:aws:dynamodb:${var.expected_scope.region}:${var.expected_scope.account_id}:table/[A-Za-z0-9_.-]{3,255}$"
            S3 = "^arn:aws:s3:::[a-z0-9][a-z0-9.-]{1,61}[a-z0-9]$"
          }[s.protected_resource_type], arn))
        ])
      ]), false
    )
    error_message = "Require integral restore windows and exact supported resource ARNs belonging to the selected tier."
  }
}

variable "audit_framework" {
  description = "Optional AWS Backup Audit Manager framework (requires AWS Config recording in the account, security-baseline root). Controls: protected by a plan, minimum frequency and retention, encrypted recovery points, manual deletion disabled, last recovery point age. null creates nothing."
  type = object({
    minimum_retention_days     = number
    maximum_recovery_point_age = optional(number, 26)
  })
  default = null
  validation {
    condition     = var.audit_framework == null || (try(var.audit_framework.minimum_retention_days, 0) >= 1 && try(var.audit_framework.maximum_recovery_point_age, 0) >= 1)
    error_message = "audit_framework needs minimum_retention_days >= 1 and maximum_recovery_point_age (hours) >= 1."
  }
}

variable "search_snapshot_repository" {
  description = "Optional manual snapshot repository for an Amazon OpenSearch Service domain: a dedicated external S3 bucket and its KMS key. Creates the role OpenSearch assumes to write snapshots; the repository itself is registered by a signed _snapshot request (docs/preimplementation/backup-recovery.md). null creates nothing."
  type = object({
    bucket_arn         = string
    bucket_kms_key_arn = optional(string)
    base_path          = optional(string, "opensearch")
  })
  default = null
  validation {
    condition     = var.search_snapshot_repository == null || (can(regex("^arn:aws:s3:::[a-z0-9][a-z0-9.-]{1,61}[a-z0-9]$", try(var.search_snapshot_repository.bucket_arn, ""))) && can(regex("^[a-z0-9][a-z0-9/_-]{0,62}$", try(var.search_snapshot_repository.base_path, ""))))
    error_message = "search_snapshot_repository needs an S3 bucket ARN and a simple base_path."
  }
}

variable "alarm_topic_arn" {
  description = "Optional existing operations topic (observability) for the alarm that watches failed deliveries of the backup alert rule. Defaults to the module's own topic."
  type        = string
  default     = null
  validation {
    condition     = var.alarm_topic_arn == null || can(regex("^arn:aws:sns:${var.expected_scope.region}:${var.expected_scope.account_id}:[A-Za-z0-9_-]{1,256}$", var.alarm_topic_arn))
    error_message = "alarm_topic_arn must be an SNS topic ARN in the expected account and Region."
  }
}

variable "tags" {
  description = "Additional resource tags; the root's provider default_tags supply project, env and managed."
  type        = map(string)
  default     = {}
  nullable    = false
}
