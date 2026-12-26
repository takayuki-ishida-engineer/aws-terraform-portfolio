variable "expected_scope" {
  description = "Caller contract for the owning root (environment, partition, Region, account). Not authentication: the root restricts its provider."
  type = object({
    environment = string
    partition   = string
    region      = string
    account_id  = string
  })
  validation {
    condition     = contains(["dev", "stg", "prod"], var.expected_scope.environment) && var.expected_scope.partition == "aws" && can(regex("^[a-z]{2}(-[a-z]+)+-[0-9]$", var.expected_scope.region)) && can(regex("^[0-9]{12}$", var.expected_scope.account_id))
    error_message = "expected_scope needs environment dev|stg|prod, partition aws, a Region name and a 12-digit account ID."
  }
}

variable "name_prefix" {
  description = "<project>-<env> prefix (docs/deployment-configuration.md section 4)."
  type        = string
  validation {
    condition     = can(regex("^[a-z][a-z0-9-]{1,30}-(dev|stg|prod)$", var.name_prefix))
    error_message = "name_prefix must be <project>-<env> in lowercase with hyphens."
  }
}

variable "instance_ids" {
  description = "Instances the controller may start and stop, keyed by a short purpose token. The controller acts on these IDs only; a queue message cannot name another instance."
  type        = map(string)
  validation {
    condition     = length(var.instance_ids) > 0 && length(var.instance_ids) <= 10 && alltrue([for k, id in var.instance_ids : can(regex("^[a-z][a-z0-9]{0,9}$", k)) && can(regex("^i-([0-9a-f]{8}|[0-9a-f]{17})$", id))])
    error_message = "instance_ids needs 1-10 entries: purpose keys ^[a-z][a-z0-9]{0,9}$ and EC2 instance IDs."
  }
}

# Defaults are the approved schedule of docs/architecture-v2.md: START 08:00 and STOP
# 19:00 Monday-Friday in America/Toronto; weekends stopped; no holiday calendar. Hour
# granularity keeps the Scheduler cron expressions and the watchdog logic identical.
variable "schedule" {
  description = "Schedule window. The cron expressions handed to ssm_operations and the watchdog configuration are both derived from it."
  type = object({
    timezone      = optional(string, "America/Toronto")
    start_hour    = optional(number, 8)
    stop_hour     = optional(number, 19)
    weekdays      = optional(list(string), ["MON", "TUE", "WED", "THU", "FRI"])
    grace_minutes = optional(number, 20)
  })
  default  = {}
  nullable = false
  validation {
    condition = (
      floor(var.schedule.start_hour) == var.schedule.start_hour && floor(var.schedule.stop_hour) == var.schedule.stop_hour &&
      var.schedule.start_hour >= 0 && var.schedule.start_hour < var.schedule.stop_hour && var.schedule.stop_hour <= 23 &&
      length(var.schedule.weekdays) > 0 && length(setsubtract(var.schedule.weekdays, ["MON", "TUE", "WED", "THU", "FRI", "SAT", "SUN"])) == 0 &&
      var.schedule.grace_minutes >= 0 && var.schedule.grace_minutes <= 120 &&
      can(regex("^[A-Za-z]+(/[A-Za-z_]+)+$", var.schedule.timezone))
    )
    error_message = "schedule needs whole hours 0 <= start < stop <= 23, weekdays from MON..SUN, grace 0-120 minutes and an IANA timezone."
  }
}

variable "lambda_artifact" {
  description = "Existing versioned ZIP of ops/lambdas/instance_schedule in the artifact bucket (bucket, key, immutable version ID). Terraform never builds or uploads code."
  type = object({
    s3_bucket         = string
    s3_key            = string
    s3_object_version = string
  })
}

variable "notification_topic_arn" {
  description = "Existing shared SNS topic (eventing / O7) for alarms and watchdog drift messages. It must use a customer managed KMS key that allows CloudWatch and this watchdog role; an AWS managed SNS key cannot receive CloudWatch alarm actions."
  type        = string
  validation {
    condition     = can(regex("^arn:aws:sns:[a-z]{2}(-[a-z]+)+-[0-9]:[0-9]{12}:[A-Za-z0-9_-]{1,256}$", var.notification_topic_arn)) && split(":", var.notification_topic_arn)[4] == var.expected_scope.account_id
    error_message = "notification_topic_arn must be an SNS topic ARN in the expected account."
  }
}

variable "notification_topic_kms_key_arn" {
  description = "Customer managed KMS key of the notification topic; the watchdog gets kms:GenerateDataKey/Decrypt on it through the SNS service only. null when the topic is unencrypted (not recommended)."
  type        = string
  default     = null
  validation {
    condition     = var.notification_topic_kms_key_arn == null || can(regex("^arn:aws:kms:[a-z]{2}(-[a-z]+)+-[0-9]:[0-9]{12}:key/[0-9a-f-]{36}$", var.notification_topic_kms_key_arn))
    error_message = "notification_topic_kms_key_arn must be null or a KMS key ARN."
  }
}

variable "queue_kms_key_arn" {
  description = "Optional customer managed KMS key for the command queue and DLQ. null uses SQS managed SSE (SSE-SQS), which encrypts at rest with no key cost; a CMK adds key-policy control and CloudTrail data-key events."
  type        = string
  default     = null
  validation {
    condition     = var.queue_kms_key_arn == null || can(regex("^arn:aws:kms:[a-z]{2}(-[a-z]+)+-[0-9]:[0-9]{12}:key/[0-9a-f-]{36}$", var.queue_kms_key_arn))
    error_message = "queue_kms_key_arn must be null or a KMS key ARN."
  }
}

variable "ebs_kms_key_arn" {
  description = "Customer managed KMS key of the instances' EBS volumes, when not the AWS managed aws/ebs key. StartInstances needs kms:CreateGrant on it for the caller; granted only for AWS resources through EC2."
  type        = string
  default     = null
  validation {
    condition     = var.ebs_kms_key_arn == null || can(regex("^arn:aws:kms:[a-z]{2}(-[a-z]+)+-[0-9]:[0-9]{12}:key/[0-9a-f-]{36}$", var.ebs_kms_key_arn))
    error_message = "ebs_kms_key_arn must be null or a KMS key ARN."
  }
}

variable "max_command_age_seconds" {
  description = "Commands older than this are dropped as stale (metric StaleCommand). 1800 s: a START that waited 30 minutes is no longer useful and must not start a host late; the watchdog then reports the missed window."
  type        = number
  default     = 1800
  validation {
    condition     = var.max_command_age_seconds >= 300 && var.max_command_age_seconds <= 7200
    error_message = "max_command_age_seconds must be 300-7200."
  }
}

variable "max_receive_count" {
  description = "Deliveries before a command moves to the DLQ. 3 covers an instance in stopping/pending (a few minutes) with the 5-minute visibility timeout."
  type        = number
  default     = 3
  validation {
    condition     = var.max_receive_count >= 1 && var.max_receive_count <= 10 && floor(var.max_receive_count) == var.max_receive_count
    error_message = "max_receive_count must be an integer 1-10."
  }
}

variable "watchdog_rate_minutes" {
  description = "Watchdog period. 15 minutes bounds detection delay below one hour at about 3,000 invocations a month (well inside the Lambda free tier)."
  type        = number
  default     = 15
  validation {
    condition     = contains([5, 10, 15, 30], var.watchdog_rate_minutes)
    error_message = "watchdog_rate_minutes must be 5, 10, 15 or 30."
  }
}

variable "log_retention_in_days" {
  description = "Lambda log retention. DEV 30 days (debugging window); STG/PROD 90 days (operational review window)."
  type        = number
  default     = 30
}

variable "log_kms_key_arn" {
  description = "Optional CMK for the Lambda log groups (passed to lambda_workload)."
  type        = string
  default     = null
}

variable "tags" {
  description = "Extra non-secret tags; module-owned Name and service tags win. project/env/managed come from the root default_tags."
  type        = map(string)
  default     = {}
}

variable "permissions_boundary_arn" {
  description = "Permissions boundary of the scheduler and function roles (class service of the permissions_boundaries module). Null keeps the role without a ceiling."
  type        = string
  default     = null
  validation {
    condition     = var.permissions_boundary_arn == null ? true : can(regex("^arn:aws:iam::[0-9]{12}:policy/[A-Za-z0-9+=,.@_/-]+$", var.permissions_boundary_arn))
    error_message = "permissions_boundary_arn must be a customer managed policy ARN."
  }
}
