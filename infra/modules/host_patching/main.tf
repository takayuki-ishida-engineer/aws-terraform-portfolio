# Patches of standalone EC2 hosts (RB-08). Only hosts with the exact patch group tag are
# reached. Nodes of EKS, Karpenter and Auto Scaling groups are replaced with a new image
# instead (RB-16) and never patched in place.
#
# Sources: Amazon Linux 2023 reads its packages from the S3 buckets of
# infra/catalog/patch-sources.json through the gateway endpoint. No other repository is
# defined here, and the baseline accepts packages of the vendor only.
#
# One host at a time, the first error ends the window. The window starts switched off.
#
# Evidence: Systems Manager User Guide "Patch Manager prerequisites", "SSM Agent
# communications with AWS managed S3 buckets"; provider documentation hashicorp/aws 6.72.0.

locals {
  prefix = "${var.scope.project}-${var.scope.environment}"
  group  = "${local.prefix}-hosts"
}

resource "aws_ssm_patch_baseline" "this" {
  name                              = "${local.prefix}-patch-baseline-hosts"
  description                       = "Security updates of Amazon Linux 2023, seven days after their release."
  operating_system                  = "AMAZON_LINUX_2023"
  approved_patches_compliance_level = "CRITICAL"
  rejected_patches                  = sort(tolist(var.rejected_patches))
  rejected_patches_action           = "BLOCK"
  approval_rule {
    approve_after_days  = var.approve_after_days
    compliance_level    = "CRITICAL"
    enable_non_security = false
    patch_filter {
      key    = "CLASSIFICATION"
      values = ["Security"]
    }
    patch_filter {
      key    = "SEVERITY"
      values = ["Critical", "Important"]
    }
  }
  tags = { Name = "${local.prefix}-patch-baseline-hosts", service = "ssm" }
}

resource "aws_ssm_patch_group" "this" {
  baseline_id = aws_ssm_patch_baseline.this.id
  patch_group = local.group
}

resource "aws_ssm_maintenance_window" "this" {
  name                       = "${local.prefix}-window-patches"
  description                = "Patches of standalone hosts, one after the other."
  schedule                   = var.window.schedule
  schedule_timezone          = var.window.time_zone
  duration                   = var.window.hours
  cutoff                     = 1
  allow_unassociated_targets = false
  enabled                    = var.enabled
  tags                       = { Name = "${local.prefix}-window-patches", service = "ssm" }
}

resource "aws_ssm_maintenance_window_target" "hosts" {
  window_id     = aws_ssm_maintenance_window.this.id
  name          = "standalone-hosts"
  description   = "Hosts with the patch group tag of this project."
  resource_type = "INSTANCE"
  targets {
    key    = "tag:PatchGroup"
    values = [local.group]
  }
}

resource "aws_ssm_maintenance_window_task" "patch" {
  window_id        = aws_ssm_maintenance_window.this.id
  name             = "install-security-updates"
  description      = "AWS-RunPatchBaseline, install, restart when needed."
  task_type        = "RUN_COMMAND"
  task_arn         = "AWS-RunPatchBaseline"
  service_role_arn = var.service_role_arn
  priority         = 1
  max_concurrency  = "1"
  max_errors       = "0"
  cutoff_behavior  = "CANCEL_TASK"
  targets {
    key    = "WindowTargetIds"
    values = [aws_ssm_maintenance_window_target.hosts.id]
  }
  task_invocation_parameters {
    run_command_parameters {
      comment         = "Reviewed baseline of ${local.prefix}"
      timeout_seconds = 3600
      parameter {
        name   = "Operation"
        values = ["Install"]
      }
      parameter {
        name   = "RebootOption"
        values = ["RebootIfNeeded"]
      }
      cloudwatch_config {
        cloudwatch_output_enabled = true
        cloudwatch_log_group_name = var.log_group_name
      }
    }
  }
}

resource "aws_cloudwatch_event_rule" "result" {
  name        = "${local.prefix}-rule-ops-patches"
  description = "Hosts that miss a required update after a window."
  state       = var.enabled ? "ENABLED" : "DISABLED"
  event_pattern = jsonencode({
    account       = [var.scope.account_id]
    source        = ["aws.ssm"]
    "detail-type" = ["Configuration Compliance State Change"]
    detail        = { "compliance-type" = ["Patch"], "compliance-status" = ["non_compliant"] }
  })
  tags = { Name = "${local.prefix}-rule-ops-patches", service = "rule" }
}

resource "aws_cloudwatch_event_target" "result" {
  rule      = aws_cloudwatch_event_rule.result.name
  target_id = "operations-bus"
  arn       = "arn:aws:events:${var.scope.region}:${var.scope.account_id}:event-bus/${var.event_bus.name}"
  role_arn  = var.event_bus.role_arn
}
