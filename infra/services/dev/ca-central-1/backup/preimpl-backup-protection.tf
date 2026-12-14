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
    selection = optional(object({
      database         = optional(bool, false)
      warehouse        = optional(bool, false)
      storage_purposes = optional(set(string), [])
      inventory_keys   = optional(set(string), [])
      ebs_tagged       = optional(bool, false)
      state_continuous = optional(bool, false)
    }))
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
        resource_keys              = optional(set(string), [])
        restore_profile_key        = optional(string)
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
  validation {
    condition = var.backup_protection == null ? true : try(
      local.backup_scope_valid && var.configuration == null && local.backup_selection != null &&
      var.backup_protection.vault_lock == null && try(var.operator_inputs.air_gapped_vault, null) != true &&
      try(var.operator_inputs.retention_matrix, null) == null &&
      var.backup_protection.vault_kms_key_arn == var.backup_key_reference.keys.backup.key_arn &&
      var.backup_protection.topic_kms_key_arn == var.backup_key_reference.keys.ops.key_arn &&
      var.backup_protection.alarm_topic_arn == var.backup_alarm_reference.topic_arn &&
      (var.backup_protection.audit_framework ? var.backup_config_reference.recorder_name != null : true) &&
      (local.backup_snapshot == null ? true : (
        local.backup_snapshot.bucket_arn == var.backup_search_snapshot_reference.bucket_arn &&
        local.backup_snapshot.bucket_kms_key_arn == var.backup_search_snapshot_reference.bucket_kms_key_arn &&
        local.backup_snapshot.base_path == var.backup_search_snapshot_reference.base_path
      )), false
    )
    error_message = "Require backup and ops keys, independent alarm route, explicit selection, no lock or air gap, and Config or dedicated A4 evidence when requested."
  }

  validation {
    condition = var.backup_protection == null ? true : try(
      length(setsubtract(local.backup_selection.storage_purposes, ["app-data","data-raw"])) == 0 &&
      length(local.backup_selection.inventory_keys) <= 100 &&
      (length(local.backup_static_targets) > 0 || local.backup_dynamic) &&
      (local.backup_state ? (
        local.backup_row.pitr_days != null && local.backup_state_arn != null &&
        var.backup_protection.state_bucket_arn == local.backup_state_arn &&
        !contains(local.backup_storage_arns, local.backup_state_arn)
      ) : var.backup_protection.state_bucket_arn == null) &&
      alltrue([for t in values(local.backup_static_targets) :
        t.resource_arn != null && !(local.backup_dynamic && t.resource_type == "EBS")
      ]) &&
      length(distinct([for t in values(local.backup_static_targets) : t.resource_arn])) == length(local.backup_static_targets) &&
      (try(length(var.operator_inputs.selections), 0) == 0 ? true : var.operator_inputs.selections == local.backup_operator_map),
      false
    )
    error_message = "Bind each selected source exactly once, separate dynamic EBS and restrict continuous backup to the STG/PROD backend."
  }

  validation {
    condition = local.backup_restore == null ? true : try(
      var.backup_protection.restore_testing != null && contains(["stg","prod"], var.scope.environment) &&
      length(local.backup_restore.selections) > 0 && length(local.backup_restore.selections) <= 20 &&
      length(distinct(local.backup_restore_keys)) == length(local.backup_restore_keys) &&
      alltrue([for k, s in local.backup_restore.selections :
        s.tier == "standard" && length(s.resource_keys) > 0 &&
        length(s.restore_metadata_overrides) == 0 &&
        s.protected_resource_type == var.backup_restore_isolation_reference.profiles[s.restore_profile_key].resource_type &&
        alltrue([for id in s.resource_keys :
          local.backup_periodic_targets[id].resource_type == s.protected_resource_type &&
          (s.protected_resource_type != "RDS" || local.backup_periodic_targets[id].source_key_arn == null ||
            local.backup_periodic_targets[id].source_key_arn == var.backup_restore_isolation_reference.profiles[s.restore_profile_key].recovery_key_arn)
        ])
      ]), false
    )
    error_message = "Restore testing requires unique static standard sources and matching isolated profiles in STG/PROD without caller overrides."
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
      standard = {
        rules             = local.backup_standard_rules
        resource_arns     = toset([for t in values(local.backup_periodic_targets) : t.resource_arn])
        not_resource_arns = []
        select_by_tag     = false
        ebs_tag_selection = false
        enabled           = length(local.backup_periodic_targets) > 0
      }
      ebs = {
        rules             = local.backup_standard_rules
        resource_arns     = []
        not_resource_arns = []
        select_by_tag     = false
        ebs_tag_selection = true
        enabled           = local.backup_dynamic
      }
      # The State bucket gets continuous backup (S3 point-in-time restore) in STG/PROD;
      # in DEV object versioning of the State bucket is the recovery mechanism.
      pitr = {
        rules = {
          continuous = { schedule = "cron(0 5 ? * * *)", delete_after_days = coalesce(local.backup_row.pitr_days, 1), continuous_backup = true, start_window_minutes = 60, completion_window_minutes = 480 }
        }
        resource_arns     = compact([local.backup_state_arn])
        not_resource_arns = []
        select_by_tag     = false
        ebs_tag_selection = false
        enabled           = local.backup_row.pitr_days != null && local.backup_state
      }
    } : k => { rules = p.rules, resource_arns = p.resource_arns, not_resource_arns = p.not_resource_arns, select_by_tag = p.select_by_tag, ebs_tag_selection = p.ebs_tag_selection } if p.enabled
  }
}

module "backup_protection" {
  source   = "../../../../modules/backup_protection"
  for_each = var.backup_protection == null ? {} : { env = var.backup_protection }

  expected_scope             = { environment = var.scope.environment, partition = var.scope.partition, region = var.scope.region, account_id = var.scope.account_id }
  name_prefix                = local.backup_name_prefix
  vault_kms_key_arn          = var.backup_key_reference.keys.backup.key_arn
  topic_kms_key_arn          = var.backup_key_reference.keys.ops.key_arn
  project_tag                = var.scope.project
  plans                      = local.backup_plans
  protect_recovery_points    = local.backup_row.protect
  break_glass_principal_arns = each.value.break_glass_principal_arns
  vault_lock                 = each.value.vault_lock
  restore_testing            = local.backup_restore_testing
  audit_framework            = each.value.audit_framework ? { minimum_retention_days = local.backup_row.audit_retention } : null
  search_snapshot_repository = each.value.search_snapshot_repository
  alarm_topic_arn            = var.backup_alarm_reference.topic_arn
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
