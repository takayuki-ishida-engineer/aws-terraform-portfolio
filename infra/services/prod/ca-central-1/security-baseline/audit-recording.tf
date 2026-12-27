# Offline proposal only. The existing design and prepared_configuration gates stay closed.
# A protected operator must authenticate the evidence separately. Matching metadata
# or a Terraform plan is not a signature, an authorization or proof of delivery.
variable "audit_recording" {
  description = "Independent account-trail and Config switches. Null keeps both off. Never supply real approvals in this portfolio."
  type = object({
    cloudtrail = optional(bool, false)
    config     = optional(bool, false)
    approval = object({
      scope                  = object({ project = string, environment = string, partition = string, account_id = string, region = string })
      services               = set(string)
      decision_id            = string
      ownership_decision_id  = string
      expires_at             = string
      cost_approved          = bool
      access_review_sha256   = string
      delivery_review_sha256 = string
      monitor_review_sha256  = string
      ops_key_arn            = string
      notification_topics    = set(string)
      monitor_roles          = map(object({ watch = string, invoke = string }))
      boundary_arn           = string
      logs_key_arn           = string
      trail = optional(object({
        arn            = string
        bucket_arn     = string
        retention_days = number
        retention_mode = string
        insights       = bool
      }))
      recorder = optional(object({
        name                 = string
        role_arn             = string
        bucket_arn           = string
        retention_days       = number
        include_global_types = bool
      }))
    })
  })
  default = null

  validation {
    condition = var.audit_recording == null ? true : try(
      var.audit_recording.approval.scope == var.scope && var.scope == local.w1_expected_scope &&
      var.audit_threat_design.account_ownership.sole_owner &&
      var.audit_recording.approval.ownership_decision_id == var.audit_threat_design.account_ownership.decision_id &&
      var.audit_recording.approval.decision_id != var.audit_recording.approval.ownership_decision_id &&
      can(regex("^OD-[A-Z0-9-]{3,60}$", var.audit_recording.approval.decision_id)) &&
      can(regex("^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z$", var.audit_recording.approval.expires_at)) &&
      timecmp(plantimestamp(), var.audit_recording.approval.expires_at) < 0 &&
      var.audit_recording.approval.cost_approved &&
      alltrue([for digest in [
        var.audit_recording.approval.access_review_sha256,
        var.audit_recording.approval.delivery_review_sha256,
        var.audit_recording.approval.monitor_review_sha256
      ] : can(regex("^[a-f0-9]{64}$", digest)) && !can(regex("^0{64}$", digest))]) &&
      var.audit_recording.approval.boundary_arn == var.security_identity_reference.permission_boundary_arn &&
      can(regex("^arn:aws:kms:${var.scope.region}:${var.scope.account_id}:key/[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$", var.audit_recording.approval.ops_key_arn)) &&
      var.audit_recording.approval.ops_key_arn != local.at_logs.key_arn &&
      var.audit_recording.approval.logs_key_arn == local.at_logs.key_arn &&
      var.audit_recording.approval.notification_topics == local.audit_topics &&
      length(var.audit_recording.approval.services) > 0 &&
      toset(keys(var.audit_recording.approval.monitor_roles)) == var.audit_recording.approval.services &&
      alltrue([for service, roles in var.audit_recording.approval.monitor_roles :
        roles.watch == "arn:aws:iam::${var.scope.account_id}:role/${local.at_prefix}-role-audit-${service}-watch" &&
        roles.invoke == "arn:aws:iam::${var.scope.account_id}:role/${local.at_prefix}-role-audit-${service}-invoke"
      ]) &&
      var.audit_recording.approval.services == toset(compact([
        var.audit_recording.cloudtrail ? "cloudtrail" : "",
        var.audit_recording.config ? "config" : ""
      ])), false
    )
    error_message = "Require a scoped, current decision for exactly the requested services with access, cost, delivery and independent monitoring evidence."
  }
  validation {
    condition = var.audit_recording == null ? true : try(
      (var.audit_recording.cloudtrail ? (
        local.at_create_trail &&
        var.audit_recording.approval.trail.arn == local.at_trail_arn &&
        var.audit_recording.approval.trail.bucket_arn == local.at_audit.bucket_arn &&
        var.audit_recording.approval.trail.retention_days == local.at_audit.object_lock.days &&
        var.audit_recording.approval.trail.retention_mode == local.at_audit.object_lock.mode &&
        var.audit_recording.approval.trail.insights == local.at_trail.insights
      ) : var.audit_recording.approval.trail == null) &&
      (var.audit_recording.config ? (
        local.at_create_config &&
        var.audit_recording.approval.recorder.name == local.at_config.name &&
        var.audit_recording.approval.recorder.role_arn == local.at_recorder_role &&
        var.audit_recording.approval.recorder.bucket_arn == local.at_config_bucket.bucket_arn &&
        var.audit_recording.approval.recorder.retention_days > 0 &&
        floor(var.audit_recording.approval.recorder.retention_days) == var.audit_recording.approval.recorder.retention_days &&
        var.audit_recording.approval.recorder.include_global_types == local.at_config.include_global_resource_types &&
        local.at_config_bucket.object_lock == null
      ) : var.audit_recording.approval.recorder == null), false
    )
    error_message = "Require the exact service, storage, retention and role readbacks for each requested switch."
  }
}

locals {
  recording_switches = {
    cloudtrail = try(var.audit_recording.cloudtrail, false)
    config     = try(var.audit_recording.config, false)
  }
  audit_topics = toset([for suffix in ["security", "security-escalation"] :
    "arn:aws:sns:${var.scope.region}:${var.scope.account_id}:${local.at_prefix}-sns-${suffix}"
  ])
  audit_watches = { for service, enabled in local.recording_switches : service => enabled if enabled }
  # Watch service state even if the account trail itself stops emitting events.
  # A healthy status is not independent evidence of end-to-end log freshness.
  audit_watch_definition = {
    cloudtrail = jsonencode({
      StartAt        = "Trail"
      TimeoutSeconds = 90
      States = {
        Trail = {
          Type       = "Task"
          Resource   = "arn:aws:states:::aws-sdk:cloudtrail:getTrailStatus"
          Parameters = { Name = local.at_trail_arn }
          Next       = "Check"
        }
        Check = {
          Type = "Choice"
          Choices = [{
            And = concat([
              { Variable = "$.IsLogging", BooleanEquals = true },
              { Variable = "$.LatestDeliveryTime", IsPresent = true }
              ], [for field in ["LatestDeliveryError", "LatestDigestDeliveryError", "LatestCloudWatchLogsDeliveryError"] : {
                Or = [{ Variable = "$.${field}", IsPresent = false }, { Variable = "$.${field}", StringEquals = "" }]
            }])
            Next = "Healthy"
          }]
          Default = "Unhealthy"
        }
        Healthy   = { Type = "Succeed" }
        Unhealthy = { Type = "Fail", Error = "TrailStatusOrDelivery" }
      }
    })
    config = jsonencode({
      StartAt        = "Recorder"
      TimeoutSeconds = 90
      States = {
        Recorder = {
          Type       = "Task"
          Resource   = "arn:aws:states:::aws-sdk:config:describeConfigurationRecorderStatus"
          Parameters = { ConfigurationRecorderNames = ["${local.at_prefix}-config"] }
          Next       = "CheckRecorder"
        }
        CheckRecorder = {
          Type = "Choice"
          Choices = [{
            And = [
              { Variable = "$.ConfigurationRecordersStatus[0].Name", StringEquals = "${local.at_prefix}-config" },
              { Variable = "$.ConfigurationRecordersStatus[0].Recording", BooleanEquals = true },
              { Variable = "$.ConfigurationRecordersStatus[0].LastStatus", StringEquals = "Success" },
              { Variable = "$.ConfigurationRecordersStatus[1]", IsPresent = false }
            ]
            Next = "Delivery"
          }]
          Default = "Unhealthy"
        }
        Delivery = {
          Type       = "Task"
          Resource   = "arn:aws:states:::aws-sdk:config:describeDeliveryChannelStatus"
          Parameters = { DeliveryChannelNames = ["${local.at_prefix}-config"] }
          Next       = "CheckDelivery"
        }
        CheckDelivery = {
          Type = "Choice"
          Choices = [{
            And = [
              { Variable = "$.DeliveryChannelsStatus[0].Name", StringEquals = "${local.at_prefix}-config" },
              { Variable = "$.DeliveryChannelsStatus[0].ConfigHistoryDeliveryInfo.LastStatus", StringEquals = "Success" },
              { Variable = "$.DeliveryChannelsStatus[1]", IsPresent = false }
            ]
            Next = "Healthy"
          }]
          Default = "Unhealthy"
        }
        Healthy   = { Type = "Succeed" }
        Unhealthy = { Type = "Fail", Error = "RecorderStatusOrDelivery" }
      }
    })
  }
}

# Read-only observer and scheduler roles must be independently provisioned and
# verified before authorization. A role name here does not create or grant it.
resource "aws_sfn_state_machine" "audit_watch" {
  for_each   = local.audit_watches
  name       = "${local.at_prefix}-sfn-audit-${each.key}"
  type       = "STANDARD"
  role_arn   = var.audit_recording.approval.monitor_roles[each.key].watch
  definition = local.audit_watch_definition[each.key]
  encryption_configuration {
    type                              = "CUSTOMER_MANAGED_KMS_KEY"
    kms_key_id                        = var.audit_recording.approval.ops_key_arn
    kms_data_key_reuse_period_seconds = 300
  }
  tags = { Name = "${local.at_prefix}-sfn-audit-${each.key}", service = "sfn" }
}

resource "aws_scheduler_schedule" "audit_watch" {
  for_each                     = local.audit_watches
  name                         = "${local.at_prefix}-schedule-audit-${each.key}"
  schedule_expression          = "rate(5 minutes)"
  schedule_expression_timezone = "UTC"
  state                        = each.value ? "ENABLED" : "DISABLED"
  flexible_time_window {
    mode = "OFF"
  }
  target {
    arn      = aws_sfn_state_machine.audit_watch[each.key].arn
    role_arn = var.audit_recording.approval.monitor_roles[each.key].invoke
    input    = "{}"
    retry_policy {
      maximum_event_age_in_seconds = 120
      maximum_retry_attempts       = 1
    }
  }
}

resource "aws_cloudwatch_metric_alarm" "audit_watch" {
  for_each            = local.audit_watches
  alarm_name          = "${local.at_prefix}-alarm-sec-audit-${each.key}"
  alarm_description   = "No successful independent audit status check. Investigate recording, delivery, permissions and the watcher."
  namespace           = "AWS/States"
  metric_name         = "ExecutionsSucceeded"
  dimensions          = { StateMachineArn = aws_sfn_state_machine.audit_watch[each.key].arn }
  statistic           = "Sum"
  period              = 300
  evaluation_periods  = 2
  datapoints_to_alarm = 2
  threshold           = 1
  comparison_operator = "LessThanThreshold"
  treat_missing_data  = "breaching"
  alarm_actions       = local.audit_topics
  tags                = { Name = "${local.at_prefix}-alarm-sec-audit-${each.key}", service = "alarm" }
}
