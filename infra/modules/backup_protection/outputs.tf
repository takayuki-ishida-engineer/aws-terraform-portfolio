output "vault_name" {
  description = "Backup vault name."
  value       = aws_backup_vault.this.name
}

output "vault_arn" {
  description = "Backup vault ARN."
  value       = aws_backup_vault.this.arn
}

output "backup_role_arn" {
  description = "AWS Backup service role. Grant it on every customer managed key that encrypts a protected resource (RDS, DynamoDB, EBS, S3) and on vault_kms_key_arn."
  value       = aws_iam_role.backup.arn
}

output "plan_ids" {
  description = "Backup plan IDs keyed by tier."
  value       = { for k, p in aws_backup_plan.this : k => p.id }
}

output "selection_contract" {
  description = "Tag contract a resource owner applies to be protected: backup=<tier> plus the env tag the provider default_tags already set."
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
