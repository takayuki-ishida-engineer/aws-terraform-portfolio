variable "name_prefix" {
  description = "Prefix of the Name tags. The permission set names stay fixed."
  type        = string
  nullable    = false
  validation {
    condition     = can(regex("^[a-z][a-z0-9-]{1,40}$", var.name_prefix))
    error_message = "name_prefix must be 2-41 lowercase letters, digits or hyphens."
  }
}

variable "project_tag" {
  description = "Value of the project tag."
  type        = string
  nullable    = false
  validation {
    condition     = can(regex("^[a-z]([a-z0-9-]{0,8}[a-z0-9])?$", var.project_tag))
    error_message = "project_tag must be the project token."
  }
}

variable "instance_arn" {
  description = "Organization instance of IAM Identity Center, attested by the access root."
  type        = string
  nullable    = false
  validation {
    condition     = can(regex("^arn:aws:sso:::instance/ssoins-[A-Za-z0-9.-]{16}$", var.instance_arn))
    error_message = "instance_arn must be an IAM Identity Center instance ARN."
  }
}

variable "target_region" {
  description = "Workload Region whose logs the investigator reads."
  type        = string
  nullable    = false
  validation {
    condition     = can(regex("^[a-z]{2}(-[a-z]+)+-[0-9]$", var.target_region))
    error_message = "target_region must be a Region name."
  }
}

variable "response" {
  description = "Table, queues and key of the threat response (output responder_access of the security-baseline root). Null creates no responder profile."
  type = object({
    table_arn              = string
    action_queue_arn       = string
    intake_queue_arn       = string
    dead_letter_queue_arns = list(string)
    key_arn                = string
    operation_workflow_arn = optional(string)
  })
  default = null
  validation {
    condition = var.response == null ? true : (
      can(regex("^arn:aws:dynamodb:${var.target_region}:[0-9]{12}:table/[a-z0-9-]+-ddb-response$", var.response.table_arn)) &&
      alltrue([for a in concat([var.response.action_queue_arn, var.response.intake_queue_arn], var.response.dead_letter_queue_arns) : can(regex("^arn:aws:sqs:${var.target_region}:[0-9]{12}:[a-z0-9-]+-sqs-response[a-z-]*$", a))]) &&
      can(regex("^arn:aws:kms:${var.target_region}:[0-9]{12}:key/[0-9a-f-]{36}$", var.response.key_arn)) &&
      (var.response.operation_workflow_arn == null || can(regex("^arn:aws:states:${var.target_region}:[0-9]{12}:stateMachine:[a-z0-9-]+-sfn-operations$", var.response.operation_workflow_arn)))
    )
    error_message = "response accepts only the table, the queues, the key and the operation workflow of the target Region."
  }
}

variable "evidence_bucket_arns" {
  description = "Evidence, audit and network log buckets."
  type        = set(string)
  nullable    = false
  validation {
    condition     = length(var.evidence_bucket_arns) >= 1 && alltrue([for a in var.evidence_bucket_arns : can(regex("^arn:aws:s3:::[a-z][a-z0-9-]+-(dev|stg|prod)-s3-(audit|evidence|network-logs)$", a))])
    error_message = "Only the audit, evidence and network-logs buckets may be read by an investigator."
  }
}

variable "evidence_key_arns" {
  description = "Keys of these buckets and of the security log groups."
  type        = set(string)
  nullable    = false
  validation {
    condition     = length(var.evidence_key_arns) >= 1 && alltrue([for a in var.evidence_key_arns : can(regex("^arn:aws:kms:${var.target_region}:[0-9]{12}:key/[0-9a-f-]{36}$", a))])
    error_message = "evidence_key_arns must be exact key ARNs of the target Region."
  }
}

variable "host_access" {
  description = "Developer access host that people reach by port forwarding: its account and its Name tag. Null creates no profile."
  type        = object({ account_id = string, host_name = string })
  default     = null
  validation {
    condition     = var.host_access == null ? true : can(regex("^[0-9]{12}$", var.host_access.account_id)) && can(regex("^${var.project_tag}-(dev|stg|prod)-ec2(-[a-z0-9]+)*$", var.host_access.host_name))
    error_message = "host_access names a workload account and the exact Name tag of one project host."
  }
}
