# =============================================================================
# Sumo Logic integration (pass 11): siem = sumo_logic_cloud_siem.
#
# AWS side: a role trusted by the Sumo Logic AWS account 926226587429 with the external
# ID <deployment>:<accountId>, both from help.sumologic.com ("Grant access to an AWS
# product", read 2026-12-12). It reads only the CloudTrail objects of this account,
# with the documented S3 actions (GetObject, GetObjectVersion, ListBucketVersions,
# ListBucket) and KMS decrypt through S3 for the encrypted trail.
#
# Sumo Logic side: a hosted collector, a CloudTrail source using AWSRoleBasedAuthentication
# (no access key), a partition with the security retention, and log monitors for the
# CloudTrail detections shared by every SIEM option. The in-cluster collection is
# kubernetes/gitops/alternatives/siem/sumologic-values.template.yaml. The provider reads
# SUMOLOGIC_ACCESSID / SUMOLOGIC_ACCESSKEY from the operator environment. HTTP sources
# are not created: their URL embeds a credential and would land in Terraform state.
# =============================================================================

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
    principal_arns = ["arn:aws:iam::926226587429:root"]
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

resource "sumologic_collector" "this" {
  name        = "${local.name_prefix}-collector"
  description = "Hosted collector for ${local.name_prefix} (Terraform managed)"
  category    = "${var.project}/${var.environment}"
  timezone    = "Etc/UTC"
  fields = {
    project     = var.project
    environment = var.environment
  }
}

resource "sumologic_cloudtrail_source" "this" {
  name          = "${local.name_prefix}-cloudtrail"
  description   = "CloudTrail of ${local.name_prefix} (role-based access)"
  category      = local.category
  content_type  = "AwsCloudTrailBucket"
  scan_interval = var.scan_interval_ms
  paused        = false
  collector_id  = sumologic_collector.this.id

  # Cloud SIEM ingestion metadata for this CloudTrail source only.
  # Activation remains blocked; see README for the computed URL state risk.
  fields = {
    _siemForward = "true"
    _parser      = "/Parsers/System/AWS/CloudTrail"
  }

  authentication {
    type     = "AWSRoleBasedAuthentication"
    role_arn = module.role.role_arn
  }

  path {
    type            = "S3BucketPathExpression"
    bucket_name     = local.bucket_name
    path_expression = "${var.cloudtrail.prefix}*"
  }
}

resource "sumologic_partition" "security" {
  name                          = replace("${local.name_prefix}_security", "-", "_")
  routing_expression            = "_sourceCategory=${local.category}"
  retention_period              = var.retention_days
  is_compliant                  = false
  is_included_in_default_search = true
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

resource "sumologic_monitor" "this" {
  for_each = local.monitors

  name             = each.value.name
  description      = "CloudTrail detection (Terraform managed)"
  type             = "MonitorsLibraryMonitor"
  content_type     = "Monitor"
  monitor_type     = "Logs"
  is_disabled      = false
  evaluation_delay = "5m"
  query_time_type  = "searchableTime"
  tags = {
    project     = var.project
    environment = var.environment
  }

  queries {
    row_id = "A"
    query  = each.value.query
  }

  trigger_conditions {
    logs_static_condition {
      critical {
        time_range = "15m"
        frequency  = "5m"
        alert {
          threshold      = 0
          threshold_type = "GreaterThan"
        }
        resolution {
          threshold      = 0
          threshold_type = "LessThanOrEqual"
        }
      }
    }
  }

  dynamic "notifications" {
    for_each = length(var.notify_emails) == 0 ? [] : [1]
    content {
      notification {
        connection_type = "Email"
        recipients      = var.notify_emails
        subject         = "Monitor Alert: {{TriggerType}} on {{Name}}"
        time_zone       = "UTC"
        message_body    = "Triggered {{TriggerType}} Alert on {{Name}}: {{QueryURL}}"
      }
      run_for_trigger_types = ["Critical", "ResolvedCritical"]
    }
  }
}
