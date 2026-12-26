# Second line of the backups: a governance lock on the main vault, a logically air-gapped
# vault with weekly copies and the account settings of AWS Backup. The module
# backup_protection keeps the main vault, its plans and the restore tests.
#
#   main vault       governance lock: nobody shortens a retention without the right to
#                    remove the lock. The irreversible compliance mode is never set here
#                    (Owner decision D-13).
#   air-gapped vault service-owned, always immutable, also against this account. Only types
#                    with the support of AWS Backup are copied.
#   Region settings  one shared setting per account and Region. existing only compares.
#
# Cost factors: a second copy of every selected recovery point.
#
# Evidence: AWS Backup Developer Guide "Logically air-gapped vault", "Vault Lock", "Feature
# availability by resource"; provider documentation hashicorp/aws 6.72.0.

locals {
  prefix = "${var.scope.project}-${var.scope.environment}"
  # Resource types that AWS Backup copies into a logically air-gapped vault, with their selection prefix.
  copyable = ["Aurora", "DocumentDB", "DynamoDB", "EBS", "EC2", "EFS", "FSx", "Neptune", "S3", "Storage Gateway", "RDS"]
}

resource "aws_backup_vault_lock_configuration" "main" {
  backup_vault_name  = var.main_vault_name
  min_retention_days = var.lock.minimum_days
  max_retention_days = var.lock.maximum_days
  # changeable_for_days would make the lock irreversible and is therefore no input.
}

resource "aws_backup_logically_air_gapped_vault" "this" {
  name               = "${local.prefix}-backup-isolated"
  min_retention_days = var.isolated.minimum_days
  max_retention_days = var.isolated.maximum_days
  encryption_key_arn = var.backup_key_arn
  tags               = { Name = "${local.prefix}-backup-isolated", service = "backup" }

  lifecycle {
    prevent_destroy = true
  }
}

resource "aws_backup_plan" "isolated" {
  name = "${local.prefix}-backup-plan-isolated"
  rule {
    rule_name                = "weekly-isolated-copy"
    target_vault_name        = var.main_vault_name
    schedule                 = "cron(0 6 ? * SUN *)"
    start_window             = 60
    completion_window        = 1440
    enable_continuous_backup = false
    lifecycle {
      delete_after = var.lock.minimum_days
    }
    copy_action {
      destination_vault_arn = aws_backup_logically_air_gapped_vault.this.arn
      lifecycle {
        delete_after = var.isolated.minimum_days
      }
    }
  }
  tags = { Name = "${local.prefix}-backup-plan-isolated", service = "backup" }
}

resource "aws_backup_selection" "isolated" {
  name         = "${local.prefix}-backup-isolated"
  plan_id      = aws_backup_plan.isolated.id
  iam_role_arn = var.backup_role_arn
  resources    = sort([for r in var.isolated.resources : r.arn])
}

resource "aws_backup_region_settings" "this" {
  for_each                            = var.region_settings.mode == "create" ? { this = var.region_settings } : {}
  resource_type_opt_in_preference     = each.value.opt_in
  resource_type_management_preference = each.value.full_management
}
