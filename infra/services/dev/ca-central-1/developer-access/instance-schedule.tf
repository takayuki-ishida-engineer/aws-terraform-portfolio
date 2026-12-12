# Optional schedule control for the developer-access host (docs/architecture-v2.md,
# "DEV RDS developer-access EC2 schedule and failure handling"). null creates nothing,
# so the committed DEV configuration is unchanged. The START/STOP schedules belong to
# the O5 ssm_operations Closed Draft (ops-automation root): pass the output
# developer_access_schedule.ssm_operations_handoff to its configuration.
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
