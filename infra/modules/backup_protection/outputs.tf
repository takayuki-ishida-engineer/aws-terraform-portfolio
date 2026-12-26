output "vault_name" {
  description = "Backup vault name."
  value       = aws_backup_vault.this.name
}

output "vault_arn" {
  description = "Backup vault ARN."
  value       = aws_backup_vault.this.arn
}

output "backup_role_arn" {
  description = "AWS Backup service role. Review vault and source key permissions separately by resource type."
  value       = aws_iam_role.backup.arn
}

output "plan_ids" {
  description = "Backup plan IDs keyed by tier."
  value       = { for k, p in aws_backup_plan.this : k => p.id }
}

output "selection_contract" {
  description = "Legacy tag contract only, without coverage evidence: backup=<tier> plus the env tag the provider default_tags already set."
  value = {
    tag_key = "backup"
    tiers   = sort(keys(var.plans))
    env     = var.expected_scope.environment
  }
}

output "alert_topic_arn" {
  description = "Encrypted SNS topic receiving backup, copy and restore failures and vault notifications. Subscriptions (mail, chat, event integration adapter) are environment inputs owned by the observability root."
  value       = aws_sns_topic.alerts.arn
}

output "topic_key_policy_requirements" {
  description = "Service principals that need kms:GenerateDataKey* and kms:Decrypt on topic_kms_key_arn."
  value       = ["events.amazonaws.com", "backup.amazonaws.com"]
}

output "alarm_names" {
  description = "CloudWatch alarm names created by the module."
  value       = [aws_cloudwatch_metric_alarm.delivery.alarm_name]
}

output "vault_lock_mode" {
  description = "governance, compliance, or null without a lock."
  value       = var.vault_lock == null ? null : (try(var.vault_lock.changeable_for_days, null) == null ? "governance" : "compliance")
}

output "restore_testing_plan_name" {
  description = "Restore testing plan name, or null."
  value       = try(aws_backup_restore_testing_plan.this[0].name, null)
}

output "audit_framework_arn" {
  description = "Audit Manager framework ARN, or null."
  value       = try(aws_backup_framework.this[0].arn, null)
}

output "search_snapshot" {
  description = "OpenSearch manual snapshot role and the body of the signed PUT _snapshot/<repository> request that registers the repository (run from the operator workstation by a principal allowed iam:PassRole on the role). null without the input."
  value = var.search_snapshot_repository == null ? null : {
    role_arn = aws_iam_role.search_snapshot[0].arn
    repository_body = jsonencode({
      type = "s3"
      settings = {
        bucket                 = element(split(":::", var.search_snapshot_repository.bucket_arn), 1)
        base_path              = var.search_snapshot_repository.base_path
        region                 = var.expected_scope.region
        role_arn               = aws_iam_role.search_snapshot[0].arn
        server_side_encryption = true
      }
    })
  }
}

output "selection_details_candidate" {
  description = "Configured selections only. Membership and actual recovery points remain unverified."
  value = { for k, p in var.plans : k => {
    plan_id          = aws_backup_plan.this[k].id
    selection_id     = aws_backup_selection.this[k].id
    selection_mode   = p.ebs_tag_selection ? "ebs_tagged" : (p.select_by_tag ? "legacy_tagged" : "explicit")
    resource_arns    = sort(tolist(p.resource_arns))
    resource_pattern = p.ebs_tag_selection ? "arn:${local.partition}:ec2:${local.region}:${local.account_id}:volume/*" : null
    required_tags = p.ebs_tag_selection ? tomap({
      backup = "standard", env = local.environment, project = var.project_tag
    }) : (p.select_by_tag ? tomap({ backup = k, env = local.environment }) : tomap({}))
  } }
}

output "restore_testing_details_candidate" {
  value = var.restore_testing == null ? null : {
    plan_name = aws_backup_restore_testing_plan.this[0].name
    selections = { for k, s in aws_backup_restore_testing_selection.this : k => {
      name                    = s.name
      protected_resource_type = s.protected_resource_type
      protected_resource_arns = sort(tolist(s.protected_resource_arns))
      selection_mode          = length(var.restore_testing.selections[k].protected_resource_arns) == 0 ? "legacy_tagged" : "explicit"
      tier                    = var.restore_testing.selections[k].tier
      validation_window_hours = s.validation_window_hours
    } }
    validation_status = "BLOCKED"
  }
}

output "backup_permission_requirements_candidate" {
  value = {
    validation_status    = "BLOCKED"
    activation_permitted = false
    backup_role_arn      = aws_iam_role.backup.arn
    vault_arn            = aws_backup_vault.this.arn
    vault_key_arn        = aws_backup_vault.this.kms_key_arn
    alert_topic_arn      = aws_sns_topic.alerts.arn
    alert_key_arn        = aws_sns_topic.alerts.kms_master_key_id
    event_rule_arn       = aws_cloudwatch_event_rule.failures.arn
    alarm_name           = aws_cloudwatch_metric_alarm.delivery.alarm_name
    alarm_destination    = one(aws_cloudwatch_metric_alarm.delivery.alarm_actions)
    snapshot_role_arn    = try(aws_iam_role.search_snapshot[0].arn, null)
    sns_publishers = {
      principals                    = ["backup.amazonaws.com", "events.amazonaws.com"]
      actions                       = ["kms:Decrypt", "kms:GenerateDataKey*"]
      execution_path_and_conditions = "OPEN"
    }
  }
}
