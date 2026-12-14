# Optional schedule control for the developer-access host (docs/architecture-v2.md,
# "DEV RDS developer-access EC2 schedule and failure handling"). null creates nothing,
# so the committed DEV configuration is unchanged. The START/STOP schedules belong to
# the O5 ssm_operations Closed Draft (ops-automation root): pass the output
# developer_access_schedule_reference_candidate through the reviewed handoff.
#
# DEV value guidance: retention 30 days, SSE-SQS. STG/PROD do not get this host
# (architecture: "do not replicate into STG/PROD automatically").

variable "instance_schedule" {
  description = "Schedule control inputs: Lambda artifact (versioned ZIP of ops/lambdas/instance_schedule), shared notification topic and optional keys/schedule overrides. null creates nothing."
  type = object({
    lambda_artifact = object({
      s3_bucket         = string
      s3_key            = string
      s3_object_version = string
    })
    notification_topic_arn         = string
    notification_topic_kms_key_arn = optional(string)
    queue_kms_key_arn              = optional(string)
    ebs_kms_key_arn                = optional(string)
    schedule = optional(object({
      timezone      = optional(string, "America/Toronto")
      start_hour    = optional(number, 8)
      stop_hour     = optional(number, 19)
      weekdays      = optional(list(string), ["MON", "TUE", "WED", "THU", "FRI"])
      grace_minutes = optional(number, 20)
    }), {})
    log_retention_in_days = optional(number, 30)
  })
  default = null

  validation {
    condition     = var.instance_schedule == null
    error_message = "M2a blocks the DEV controller, queue mapping and watchdog."
  }

  validation {
    condition = var.instance_schedule == null ? true : try(
      local.environment == "dev" && local.region == "ca-central-1" &&
      var.instance_schedule.schedule.timezone == "America/Toronto" &&
      var.instance_schedule.schedule.start_hour == 8 && var.instance_schedule.schedule.stop_hour == 19 &&
      var.instance_schedule.schedule.weekdays == tolist(["MON","TUE","WED","THU","FRI"]) &&
      var.instance_schedule.schedule.grace_minutes >= 0 && var.instance_schedule.schedule.grace_minutes <= 120 &&
      floor(var.instance_schedule.schedule.grace_minutes) == var.instance_schedule.schedule.grace_minutes &&
      var.instance_schedule.log_retention_in_days == 30 &&
      can(regex("^[a-z0-9][a-z0-9.-]{1,61}[a-z0-9]$", var.instance_schedule.lambda_artifact.s3_bucket)) &&
      !strcontains(var.instance_schedule.lambda_artifact.s3_bucket, "..") &&
      !can(regex("^[0-9]+([.][0-9]+){3}$", var.instance_schedule.lambda_artifact.s3_bucket)) &&
      length(var.instance_schedule.lambda_artifact.s3_key) <= 1024 &&
      can(regex("^([A-Za-z0-9_-][A-Za-z0-9._-]*/)*[A-Za-z0-9_-][A-Za-z0-9._-]*[.]zip$", var.instance_schedule.lambda_artifact.s3_key)) &&
      length(var.instance_schedule.lambda_artifact.s3_object_version) <= 1024 &&
      var.instance_schedule.lambda_artifact.s3_object_version != "null" &&
      can(regex("^[A-Za-z0-9._+/=-]+$", var.instance_schedule.lambda_artifact.s3_object_version)) &&
      can(regex("^arn:aws:sns:${local.region}:${var.aws_account_id}:[A-Za-z0-9_-]{1,256}$", var.instance_schedule.notification_topic_arn)) &&
      alltrue([for key in [var.instance_schedule.notification_topic_kms_key_arn,var.instance_schedule.queue_kms_key_arn,var.instance_schedule.ebs_kms_key_arn] :
        key == null ? true : can(regex("^arn:aws:kms:${local.region}:${var.aws_account_id}:key/[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$",key))
      ]), false
    )
    error_message = "Require fixed DEV weekdays, Toronto hours, bounded grace, versioned ZIP and scoped notification and key references."
  }
}

module "instance_schedule" {
  source   = "../../../../modules/instance_schedule_controller"
  for_each = var.instance_schedule == null ? {} : { this = var.instance_schedule }

  expected_scope                 = { environment = local.environment, partition = "aws", region = local.region, account_id = var.aws_account_id }
  name_prefix                    = local.name_prefix
  instance_ids                   = { devaccess = module.developer_access.instance_id }
  lambda_artifact                = each.value.lambda_artifact
  notification_topic_arn         = each.value.notification_topic_arn
  notification_topic_kms_key_arn = each.value.notification_topic_kms_key_arn
  queue_kms_key_arn              = each.value.queue_kms_key_arn
  ebs_kms_key_arn                = each.value.ebs_kms_key_arn
  schedule                       = each.value.schedule
  log_retention_in_days          = each.value.log_retention_in_days
}

output "developer_access_schedule" {
  description = "Hand-off to ops-automation (ssm_operations configuration) and alarm inventory. null while instance_schedule is null."
  value = try({
    ssm_operations_handoff = module.instance_schedule["this"].ssm_operations_handoff
    alarm_names            = module.instance_schedule["this"].alarm_names
  }, null)
}

locals {
  schedule_handoff = try(module.instance_schedule["this"].ssm_operations_handoff, null)
  schedule_dlq     = try(module.instance_schedule["this"].queue_arns.dlq, null)
}

output "developer_access_schedule_reference_candidate" {
  value = var.instance_schedule == null ? null : {
    schema_version = 1
    status = "BLOCKED"
    activation_permitted = false
    scope = { project = var.project, environment = local.environment, partition = "aws", account_id = var.aws_account_id, region = local.region }
    handoff = local.schedule_handoff
    dlq_arn = local.schedule_dlq
  }
  precondition {
    condition = var.instance_schedule == null ? true : try(
      local.schedule_handoff.compatible &&
      local.environment == "dev" &&
      local.schedule_handoff.schedule_group == "${local.name_prefix}-schedule-instance" &&
      local.schedule_handoff.queue_arn == "arn:aws:sqs:${local.region}:${var.aws_account_id}:${local.name_prefix}-sqs-schedule" &&
      local.schedule_handoff.scheduler_role_arn == "arn:aws:iam::${var.aws_account_id}:role/${local.name_prefix}-role-schedule-instance" &&
      local.schedule_dlq == "arn:aws:sqs:${local.region}:${var.aws_account_id}:${local.name_prefix}-sqs-schedule-dlq" &&
      local.schedule_handoff.timezone == "America/Toronto" &&
      local.schedule_handoff.cron_expressions == tomap({start="cron(0 8 ? * MON,TUE,WED,THU,FRI *)",stop="cron(0 19 ? * MON,TUE,WED,THU,FRI *)"}), false
    )
    error_message = "Require the actual DEV schedule group, role, command queue, dead-letter queue and exact compatible cron map."
  }
}
