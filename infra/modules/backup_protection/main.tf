# Pre-implementation (local branch asset, pass 8): environment backup protection with
# AWS Backup. One vault per environment (customer managed key, deletion guarded),
# one plan per protection tier with explicit or bounded tag selections,
# the AWS Backup service role, failure alerting (EventBridge job state changes and
# vault notifications to an encrypted SNS topic, plus an alarm on failed deliveries),
# and optional Vault Lock, restore testing, Audit Manager framework and an OpenSearch
# manual snapshot role. Nothing here runs a backup or a restore; recovery targets
# and manual steps belong to the PROD operations documentation.
#
# Cross-Region and cross-account copies are out of scope (AGENTS.md: cross-Region
# replication and disaster recovery orchestration), so no copy_action is defined.

locals {
  environment = var.expected_scope.environment
  partition   = var.expected_scope.partition
  account_id  = var.expected_scope.account_id
  region      = var.expected_scope.region

  vault_name = "${var.name_prefix}-backup-vault"
  # Restore testing plan, selection and framework names allow letters, digits and
  # underscores only (documented naming exception).
  underscored = replace(var.name_prefix, "-", "_")

  tags = merge(var.tags, { service = "backup" })

  managed_policies = {
    backup     = "arn:${local.partition}:iam::aws:policy/service-role/AWSBackupServiceRolePolicyForBackup"
    restores   = "arn:${local.partition}:iam::aws:policy/service-role/AWSBackupServiceRolePolicyForRestores"
    s3_backup  = "arn:${local.partition}:iam::aws:policy/AWSBackupServiceRolePolicyForS3Backup"
    s3_restore = "arn:${local.partition}:iam::aws:policy/AWSBackupServiceRolePolicyForS3Restore"
  }

  failure_states = ["FAILED", "ABORTED", "EXPIRED", "PARTIAL"]
}

# ---------------------------------------------------------------------------
# Service role
# ---------------------------------------------------------------------------

data "aws_iam_policy_document" "backup_trust" {
  statement {
    actions = ["sts:AssumeRole"]
    principals {
      type        = "Service"
      identifiers = ["backup.amazonaws.com"]
    }
    condition {
      test     = "StringEquals"
      variable = "aws:SourceAccount"
      values   = [local.account_id]
    }
  }
}

resource "aws_iam_role" "backup" {
  name                 = "${var.name_prefix}-role-backup"
  description          = "AWS Backup service role for the ${local.environment} backup plans and restores."
  assume_role_policy   = data.aws_iam_policy_document.backup_trust.json
  max_session_duration = 3600
  tags                 = merge(local.tags, { Name = "${var.name_prefix}-role-backup", service = "role" })
}

resource "aws_iam_role_policy_attachment" "backup" {
  for_each   = local.managed_policies
  role       = aws_iam_role.backup.name
  policy_arn = each.value
}

# ---------------------------------------------------------------------------
# Vault
# ---------------------------------------------------------------------------

resource "aws_backup_vault" "this" {
  name          = local.vault_name
  kms_key_arn   = var.vault_kms_key_arn
  force_destroy = false
  tags          = merge(local.tags, { Name = local.vault_name })

  lifecycle {
    prevent_destroy = true
  }
}

data "aws_iam_policy_document" "vault" {
  statement {
    sid    = "DenyRecoveryPointDeletion"
    effect = "Deny"
    actions = [
      "backup:DeleteRecoveryPoint",
      "backup:UpdateRecoveryPointLifecycle",
      "backup:DisassociateRecoveryPoint",
    ]
    resources = ["*"]
    principals {
      type        = "AWS"
      identifiers = ["*"]
    }
    dynamic "condition" {
      for_each = length(var.break_glass_principal_arns) == 0 ? [] : [1]
      content {
        test     = "ArnNotEquals"
        variable = "aws:PrincipalArn"
        values   = sort(tolist(var.break_glass_principal_arns))
      }
    }
  }
}

resource "aws_backup_vault_policy" "this" {
  count             = var.protect_recovery_points ? 1 : 0
  backup_vault_name = aws_backup_vault.this.name
  policy            = data.aws_iam_policy_document.vault.json
}

resource "aws_backup_vault_lock_configuration" "this" {
  count               = var.vault_lock == null ? 0 : 1
  backup_vault_name   = aws_backup_vault.this.name
  min_retention_days  = var.vault_lock.min_retention_days
  max_retention_days  = var.vault_lock.max_retention_days
  changeable_for_days = var.vault_lock.changeable_for_days

  lifecycle {
    prevent_destroy = true
  }
}

# ---------------------------------------------------------------------------
# Plans and selections
# ---------------------------------------------------------------------------

resource "aws_backup_plan" "this" {
  for_each = var.plans
  name     = "${var.name_prefix}-backup-plan-${each.key}"

  dynamic "rule" {
    for_each = each.value.rules
    content {
      rule_name                = rule.key
      target_vault_name        = aws_backup_vault.this.name
      schedule                 = rule.value.schedule
      enable_continuous_backup = rule.value.continuous_backup
      start_window             = rule.value.start_window_minutes
      completion_window        = rule.value.completion_window_minutes
      recovery_point_tags      = merge(local.tags, { Name = "${var.name_prefix}-backup-${each.key}-${rule.key}", tier = each.key })

      lifecycle {
        delete_after = rule.value.delete_after_days
      }
    }
  }

  tags = merge(local.tags, { Name = "${var.name_prefix}-backup-plan-${each.key}" })
}

resource "aws_backup_selection" "this" {
  for_each      = var.plans
  name          = "${var.name_prefix}-backup-sel-${each.key}"
  plan_id       = aws_backup_plan.this[each.key].id
  iam_role_arn  = aws_iam_role.backup.arn
  resources     = each.value.ebs_tag_selection ? ["arn:${local.partition}:ec2:${local.region}:${local.account_id}:volume/*"] : concat(each.value.select_by_tag ? ["*"] : [], sort(tolist(each.value.resource_arns)))
  not_resources = sort(tolist(each.value.not_resource_arns))

  # The volume pattern and all three tags must match together.
  dynamic "condition" {
    for_each = each.value.ebs_tag_selection ? [1] : []
    content {
      string_equals {
        key   = "aws:ResourceTag/backup"
        value = "standard"
      }
      string_equals {
        key   = "aws:ResourceTag/env"
        value = local.environment
      }
      string_equals {
        key   = "aws:ResourceTag/project"
        value = var.project_tag
      }
    }
  }

  # Legacy direct callers can still narrow their selection by tier and environment.
  dynamic "condition" {
    for_each = each.value.select_by_tag ? [1] : []
    content {
      string_equals {
        key   = "aws:ResourceTag/backup"
        value = each.key
      }
      string_equals {
        key   = "aws:ResourceTag/env"
        value = local.environment
      }
    }
  }

  depends_on = [aws_iam_role_policy_attachment.backup]
}

# ---------------------------------------------------------------------------
# Failure alerting
# ---------------------------------------------------------------------------

resource "aws_sns_topic" "alerts" {
  name              = "${var.name_prefix}-sns-backup"
  kms_master_key_id = var.topic_kms_key_arn
  tags              = merge(local.tags, { Name = "${var.name_prefix}-sns-backup", service = "sns" })
}

data "aws_iam_policy_document" "alerts" {
  statement {
    sid       = "EventBridgeBackupFailures"
    actions   = ["sns:Publish"]
    resources = [aws_sns_topic.alerts.arn]
    principals {
      type        = "Service"
      identifiers = ["events.amazonaws.com"]
    }
    condition {
      test     = "ArnEquals"
      variable = "aws:SourceArn"
      values   = [aws_cloudwatch_event_rule.failures.arn]
    }
  }
  statement {
    sid       = "BackupVaultNotifications"
    actions   = ["sns:Publish"]
    resources = [aws_sns_topic.alerts.arn]
    principals {
      type        = "Service"
      identifiers = ["backup.amazonaws.com"]
    }
    condition {
      test     = "StringEquals"
      variable = "aws:SourceAccount"
      values   = [local.account_id]
    }
    condition {
      test     = "ArnEquals"
      variable = "aws:SourceArn"
      values   = [aws_backup_vault.this.arn]
    }
  }
  statement {
    sid       = "DenyInsecureTransport"
    effect    = "Deny"
    actions   = ["sns:Publish"]
    resources = [aws_sns_topic.alerts.arn]
    principals {
      type        = "AWS"
      identifiers = ["*"]
    }
    condition {
      test     = "Bool"
      variable = "aws:SecureTransport"
      values   = ["false"]
    }
  }
}

resource "aws_sns_topic_policy" "alerts" {
  arn    = aws_sns_topic.alerts.arn
  policy = data.aws_iam_policy_document.alerts.json
}

resource "aws_cloudwatch_event_rule" "failures" {
  name        = "${var.name_prefix}-rule-backup-failed"
  description = "AWS Backup backup, copy and restore jobs that failed, aborted, expired or completed partially."
  event_pattern = jsonencode({
    source  = ["aws.backup"]
    account = [local.account_id]
    region  = [local.region]
    "$or" = [
      { "detail-type" = ["Backup Job State Change", "Copy Job State Change"], detail = { state = local.failure_states } },
      { "detail-type" = ["Restore Job State Change"], detail = { status = local.failure_states } }
    ]
  })
  tags = merge(local.tags, { Name = "${var.name_prefix}-rule-backup-failed", service = "rule" })
}

resource "aws_cloudwatch_event_target" "failures" {
  rule       = aws_cloudwatch_event_rule.failures.name
  target_id  = "backup-alerts"
  depends_on = [aws_sns_topic_policy.alerts]
  arn        = aws_sns_topic.alerts.arn
}

resource "aws_backup_vault_notifications" "this" {
  backup_vault_name = aws_backup_vault.this.name
  sns_topic_arn     = aws_sns_topic.alerts.arn
  backup_vault_events = [
    "COPY_JOB_FAILED",
    "RESTORE_JOB_COMPLETED",
    "RECOVERY_POINT_MODIFIED",
    "S3_BACKUP_OBJECT_FAILED",
    "S3_RESTORE_OBJECT_FAILED",
  ]
  depends_on = [aws_sns_topic_policy.alerts]
}

resource "aws_cloudwatch_metric_alarm" "delivery" {
  alarm_name          = "${var.name_prefix}-alarm-backup-delivery"
  alarm_description   = "The backup failure rule could not deliver to its SNS topic; backup failures may go unnoticed."
  namespace           = "AWS/Events"
  metric_name         = "FailedInvocations"
  dimensions          = { RuleName = aws_cloudwatch_event_rule.failures.name }
  statistic           = "Sum"
  period              = 300
  evaluation_periods  = 1
  threshold           = 1
  comparison_operator = "GreaterThanOrEqualToThreshold"
  treat_missing_data  = "notBreaching"
  alarm_actions       = [coalesce(var.alarm_topic_arn, aws_sns_topic.alerts.arn)]
  tags                = merge(local.tags, { Name = "${var.name_prefix}-alarm-backup-delivery", service = "alarm" })
}

# ---------------------------------------------------------------------------
# Optional restore testing (recovery automation)
# ---------------------------------------------------------------------------

resource "aws_backup_restore_testing_plan" "this" {
  count                        = var.restore_testing == null ? 0 : 1
  name                         = "${local.underscored}_backup_restore"
  schedule_expression          = var.restore_testing.schedule
  schedule_expression_timezone = "Etc/UTC"
  start_window_hours           = var.restore_testing.start_window_hours

  recovery_point_selection {
    algorithm             = "LATEST_WITHIN_WINDOW"
    include_vaults        = [aws_backup_vault.this.arn]
    recovery_point_types  = ["SNAPSHOT"]
    selection_window_days = var.restore_testing.selection_window_days
  }

  tags = merge(local.tags, { Name = "${local.underscored}_backup_restore" })
}

resource "aws_backup_restore_testing_selection" "this" {
  for_each                  = var.restore_testing == null ? {} : var.restore_testing.selections
  name                      = "${local.underscored}_restore_${each.key}"
  restore_testing_plan_name = aws_backup_restore_testing_plan.this[0].name
  protected_resource_type   = each.value.protected_resource_type
  iam_role_arn              = aws_iam_role.backup.arn
  # The provider takes either exact ARNs or the tag conditions below, never both.
  protected_resource_arns    = length(each.value.protected_resource_arns) == 0 ? null : sort(tolist(each.value.protected_resource_arns))
  validation_window_hours    = each.value.validation_window_hours
  restore_metadata_overrides = length(each.value.restore_metadata_overrides) == 0 ? null : each.value.restore_metadata_overrides

  dynamic "protected_resource_conditions" {
    for_each = length(each.value.protected_resource_arns) == 0 ? [1] : []
    content {
      string_equals {
        key   = "aws:ResourceTag/backup"
        value = each.value.tier
      }
      string_equals {
        key   = "aws:ResourceTag/env"
        value = local.environment
      }
    }
  }
}

# ---------------------------------------------------------------------------
# Optional Audit Manager framework (backup failure and coverage monitoring)
# ---------------------------------------------------------------------------

resource "aws_backup_framework" "this" {
  count       = var.audit_framework == null ? 0 : 1
  name        = "${local.underscored}_backup_controls"
  description = "Backup coverage, retention, encryption, deletion and recency controls for ${local.environment}."

  control {
    name = "BACKUP_RESOURCES_PROTECTED_BY_BACKUP_PLAN"
    scope {
      tags = { env = local.environment }
    }
  }

  control {
    name = "BACKUP_PLAN_MIN_FREQUENCY_AND_MIN_RETENTION_CHECK"
    input_parameter {
      name  = "requiredFrequencyUnit"
      value = "days"
    }
    input_parameter {
      name  = "requiredFrequencyValue"
      value = "1"
    }
    input_parameter {
      name  = "requiredRetentionDays"
      value = tostring(var.audit_framework.minimum_retention_days)
    }
  }

  control {
    name = "BACKUP_RECOVERY_POINT_MINIMUM_RETENTION_CHECK"
    input_parameter {
      name  = "requiredRetentionDays"
      value = tostring(var.audit_framework.minimum_retention_days)
    }
  }

  control {
    name = "BACKUP_RECOVERY_POINT_ENCRYPTED"
  }

  control {
    name = "BACKUP_RECOVERY_POINT_MANUAL_DELETION_DISABLED"
  }

  control {
    name = "BACKUP_LAST_RECOVERY_POINT_CREATED"
    input_parameter {
      name  = "recoveryPointAgeUnit"
      value = "hours"
    }
    input_parameter {
      name  = "recoveryPointAgeValue"
      value = tostring(var.audit_framework.maximum_recovery_point_age)
    }
    scope {
      tags = { env = local.environment }
    }
  }

  tags = merge(local.tags, { Name = "${local.underscored}_backup_controls" })
}

# ---------------------------------------------------------------------------
# Optional OpenSearch Service manual snapshot role
# ---------------------------------------------------------------------------

data "aws_iam_policy_document" "search_snapshot_trust" {
  count = var.search_snapshot_repository == null ? 0 : 1
  statement {
    actions = ["sts:AssumeRole"]
    principals {
      type        = "Service"
      identifiers = ["es.amazonaws.com"]
    }
    condition {
      test     = "StringEquals"
      variable = "aws:SourceAccount"
      values   = [local.account_id]
    }
  }
}

data "aws_iam_policy_document" "search_snapshot" {
  count = var.search_snapshot_repository == null ? 0 : 1
  statement {
    sid       = "ListSnapshotPrefix"
    actions   = ["s3:ListBucket"]
    resources = [var.search_snapshot_repository.bucket_arn]
    condition {
      test     = "StringLike"
      variable = "s3:prefix"
      values   = ["${var.search_snapshot_repository.base_path}/*", var.search_snapshot_repository.base_path]
    }
  }
  statement {
    sid       = "ReadWriteSnapshots"
    actions   = ["s3:GetObject", "s3:PutObject", "s3:DeleteObject"]
    resources = ["${var.search_snapshot_repository.bucket_arn}/${var.search_snapshot_repository.base_path}/*"]
  }
  dynamic "statement" {
    for_each = try(var.search_snapshot_repository.bucket_kms_key_arn, null) == null ? [] : [1]
    content {
      sid       = "SnapshotBucketKey"
      actions   = ["kms:Decrypt", "kms:GenerateDataKey"]
      resources = [var.search_snapshot_repository.bucket_kms_key_arn]
      condition {
        test     = "StringEquals"
        variable = "kms:ViaService"
        values   = ["s3.${local.region}.amazonaws.com"]
      }
    }
  }
}

resource "aws_iam_role" "search_snapshot" {
  count              = var.search_snapshot_repository == null ? 0 : 1
  name               = "${var.name_prefix}-role-search-snapshot"
  description        = "Role Amazon OpenSearch Service assumes to write manual snapshots."
  assume_role_policy = data.aws_iam_policy_document.search_snapshot_trust[0].json
  tags               = merge(local.tags, { Name = "${var.name_prefix}-role-search-snapshot", service = "role" })
}

resource "aws_iam_role_policy" "search_snapshot" {
  count  = var.search_snapshot_repository == null ? 0 : 1
  name   = "${var.name_prefix}-policy-search-snapshot"
  role   = aws_iam_role.search_snapshot[0].id
  policy = data.aws_iam_policy_document.search_snapshot[0].json
}
