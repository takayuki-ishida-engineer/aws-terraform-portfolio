# AWS trust and complementary CloudTrail polling handoff. External source
# registration remains blocked pending ownership and state custody review.
locals {
  name_prefix = "${var.project}-${var.environment}"
  category    = "${var.project}/${var.environment}/aws/cloudtrail"
  bucket_name = trimprefix(var.cloudtrail.bucket_arn, "arn:aws:s3:::")
}

module "role" {
  source = "../saas_integration_role"

  name_prefix = local.name_prefix
  purpose     = "sumologic"
  vendor = {
    principal_arns = var.sumo.principal_arns
    external_id    = "${var.sumo.deployment}:${var.sumo.account_id}"
  }
  # The S3 actions are granted through s3_read on the trail bucket only; the action list
  # here is the minimum the role must allow besides them.
  read_actions = ["s3:GetBucketLocation"]
  s3_read = {
    bucket_arns  = [var.cloudtrail.bucket_arn]
    prefixes     = ["${var.cloudtrail.prefix}*"]
    kms_key_arns = [var.cloudtrail.kms_key_arn]
    region       = var.cloudtrail.region
  }
  tags = var.tags
}

locals {
  monitors = {
    root_usage = {
      name  = "${local.name_prefix} AWS root user activity"
      query = "_sourceCategory=${local.category} | json field=_raw \"userIdentity.type\" as identity_type nodrop | where identity_type = \"Root\""
    }
    trail_tamper = {
      name  = "${local.name_prefix} CloudTrail logging stopped or deleted"
      query = "_sourceCategory=${local.category} | json field=_raw \"eventName\" as event_name | where event_name in (\"StopLogging\", \"DeleteTrail\", \"UpdateTrail\")"
    }
    kms_deletion = {
      name  = "${local.name_prefix} KMS key scheduled for deletion"
      query = "_sourceCategory=${local.category} | json field=_raw \"eventName\" as event_name | where event_name = \"ScheduleKeyDeletion\""
    }
  }
}

module "config" {
  source = "../sumologic_config"

  project           = var.project
  environment       = var.environment
  retention_days    = var.retention_days
  notify_emails     = var.notify_emails
  security_category = local.category
  log_monitors      = local.monitors
}

removed {
  from = sumologic_cloudtrail_source.this
  lifecycle {
    destroy = false
  }
}

moved {
  from = sumologic_collector.this
  to   = module.config.sumologic_collector.this
}

moved {
  from = sumologic_partition.security
  to   = module.config.sumologic_partition.security
}

moved {
  from = sumologic_monitor.this
  to   = module.config.sumologic_monitor.this
}
