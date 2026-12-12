# Pre-implementation (local branch asset, pass 8): environment backup protection
# (infra/modules/backup_protection). The DEV/STG/PROD retention matrix below is a
# design value from docs/preimplementation/backup-recovery.md; the materializer copies
# this file into the STG and PROD roots, where var.scope.environment selects the row.
#
# M2a: backup_protection must stay null, so nothing is created and the Closed Draft
# activation of this root (configuration = null, backup_plan fixture) is unchanged.

variable "backup_protection" {
  description = "Environment backup protection inputs. Key ARNs, the State bucket ARN and break-glass roles are environment inputs (never invented)."
  type = object({
    vault_kms_key_arn          = string
    topic_kms_key_arn          = string
    state_bucket_arn           = optional(string)
    break_glass_principal_arns = optional(set(string), [])
    alarm_topic_arn            = optional(string)
    vault_lock = optional(object({
      min_retention_days  = number
      max_retention_days  = number
      changeable_for_days = optional(number)
    }))
    restore_testing = optional(object({
      schedule              = string
      selection_window_days = optional(number, 7)
      start_window_hours    = optional(number, 4)
      selections = map(object({
        protected_resource_type    = string
        tier                       = string
        validation_window_hours    = optional(number, 4)
        restore_metadata_overrides = optional(map(string), {})
      }))
    }))
    audit_framework = optional(bool, false)
    search_snapshot_repository = optional(object({
      bucket_arn         = string
      bucket_kms_key_arn = optional(string)
      base_path          = optional(string, "opensearch")
    }))
  })
  default = null
  validation {
    condition     = var.backup_protection == null
    error_message = "M2a draft only. backup_protection must remain null pending authorization."
  }
}

locals {
  backup_name_prefix = "${var.scope.project}-${var.scope.environment}"

  # Design matrix (backup-recovery.md section 3). Daily snapshots at 05:00 UTC
  # (01:00 or 00:00 in Montreal), outside the business-hours scheduler window.
  backup_matrix = {
    dev  = { daily_days = 7, monthly_days = null, pitr_days = null, protect = false, audit_retention = 7 }
    stg  = { daily_days = 14, monthly_days = null, pitr_days = 14, protect = true, audit_retention = 14 }
    prod = { daily_days = 35, monthly_days = 365, pitr_days = 35, protect = true, audit_retention = 35 }
  }
  backup_row = local.backup_matrix[var.scope.environment]

  # Every rule and tier object carries the same attributes so the maps unify; rows with
  # a null retention or a missing State bucket ARN are filtered out.
  backup_standard_rules = {
    for k, r in {
      daily   = { schedule = "cron(0 5 ? * * *)", delete_after_days = local.backup_row.daily_days, continuous_backup = false, start_window_minutes = 60, completion_window_minutes = 480 }
      monthly = { schedule = "cron(0 6 1 * ? *)", delete_after_days = local.backup_row.monthly_days, continuous_backup = false, start_window_minutes = 60, completion_window_minutes = 720 }
    } : k => r if r.delete_after_days != null
  }

  backup_plans = {
    for k, p in {
      # Tag backup=standard: RDS/Aurora snapshots (in addition to native automated
      # backups), DynamoDB, EBS volumes of Kubernetes PVs (StorageClass tags), EC2.
      standard = {
        rules             = local.backup_standard_rules
        resource_arns     = []
        not_resource_arns = []
        select_by_tag     = true
        enabled           = true
      }
      # The State bucket gets continuous backup (S3 point-in-time restore) in STG/PROD;
      # in DEV object versioning of the State bucket is the recovery mechanism.
      pitr = {
        rules = {
          continuous = { schedule = "cron(0 5 ? * * *)", delete_after_days = coalesce(local.backup_row.pitr_days, 1), continuous_backup = true, start_window_minutes = 60, completion_window_minutes = 480 }
        }
        resource_arns     = compact([try(var.backup_protection.state_bucket_arn, null)])
        not_resource_arns = []
        select_by_tag     = false
        enabled           = local.backup_row.pitr_days != null && try(var.backup_protection.state_bucket_arn, null) != null
      }
    } : k => { rules = p.rules, resource_arns = p.resource_arns, not_resource_arns = p.not_resource_arns, select_by_tag = p.select_by_tag } if p.enabled
  }
}

module "backup_protection" {
  source   = "../../../../modules/backup_protection"
  for_each = var.backup_protection == null ? {} : { env = var.backup_protection }

  expected_scope             = { environment = var.scope.environment, partition = var.scope.partition, region = var.scope.region, account_id = var.scope.account_id }
  name_prefix                = local.backup_name_prefix
  vault_kms_key_arn          = each.value.vault_kms_key_arn
  topic_kms_key_arn          = each.value.topic_kms_key_arn
  plans                      = local.backup_plans
  protect_recovery_points    = local.backup_row.protect
  break_glass_principal_arns = each.value.break_glass_principal_arns
  vault_lock                 = each.value.vault_lock
  restore_testing            = each.value.restore_testing
  audit_framework            = each.value.audit_framework ? { minimum_retention_days = local.backup_row.audit_retention } : null
  search_snapshot_repository = each.value.search_snapshot_repository
  alarm_topic_arn            = each.value.alarm_topic_arn
}

output "backup_protection" {
  description = "Vault, role, plan, alert and selection contract outputs. Empty while the input is null."
  value = { for k, m in module.backup_protection : k => {
    vault_arn                     = m.vault_arn
    backup_role_arn               = m.backup_role_arn
    plan_ids                      = m.plan_ids
    selection_contract            = m.selection_contract
    alert_topic_arn               = m.alert_topic_arn
    topic_key_policy_requirements = m.topic_key_policy_requirements
    alarm_names                   = m.alarm_names
    vault_lock_mode               = m.vault_lock_mode
    restore_testing_plan_name     = m.restore_testing_plan_name
    audit_framework_arn           = m.audit_framework_arn
    search_snapshot               = m.search_snapshot
  } }
}
