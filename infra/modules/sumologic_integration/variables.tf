variable "project" {
  description = "Required project token. Names are <project>-<env>-<type>[-<purpose>]."
  type        = string
  nullable    = false
  validation {
    condition     = can(regex("^[a-z][a-z0-9-]{0,14}[a-z0-9]$", var.project))
    error_message = "project must be lowercase letters, digits or hyphens."
  }
}

variable "environment" {
  description = "Required environment token (dev, stg, prod)."
  type        = string
  nullable    = false
  validation {
    condition     = contains(["dev", "stg", "prod"], var.environment)
    error_message = "environment must be dev, stg or prod."
  }
}

variable "sumo" {
  description = "Required Sumo Logic organization facts: deployment (lowercase, for example us2, ca) and account (organization) ID. Together they form the documented external ID <deployment>:<accountId> (help.sumologic.com, grant access to an AWS product)."
  type = object({
    deployment     = string
    account_id     = string
    principal_arns = optional(set(string), [])
  })
  nullable = false
  validation {
    condition     = contains(["au", "ca", "ch", "de", "esc", "eu", "fed", "jp", "kr", "us1", "us2"], var.sumo.deployment) && can(regex("^[0-9A-Fa-f]{6,32}$", var.sumo.account_id))
    error_message = "sumo.deployment must be a documented deployment token and account_id the hexadecimal organization ID."
  }
  validation {
    condition = try(
      length(var.sumo.principal_arns) > 0 && alltrue([
        for arn in var.sumo.principal_arns :
        can(regex("^arn:aws:iam::[0-9]{12}:(root|role/[A-Za-z0-9+=,.@_/-]{1,512})$", arn))
      ]), false
    )
    error_message = "Provide the documented Sumo Logic IAM account root or role ARNs for the deployment."
  }
}

variable "cloudtrail" {
  description = "Required CloudTrail log location (audit logging root output): bucket ARN, the object prefix up to the account (AWSLogs/<account>/CloudTrail/), the KMS key that encrypts the objects and the region."
  type = object({
    bucket_arn  = string
    prefix      = string
    kms_key_arn = string
    region      = string
  })
  nullable = false
  validation {
    condition     = can(regex("^arn:aws:s3:::[a-z0-9][a-z0-9.-]{1,61}[a-z0-9]$", var.cloudtrail.bucket_arn)) && can(regex("^([A-Za-z0-9!_.'()-]+/)+$", var.cloudtrail.prefix)) && can(regex("^arn:aws:kms:[a-z0-9-]+:[0-9]{12}:key/[a-f0-9-]{36}$", var.cloudtrail.kms_key_arn))
    error_message = "cloudtrail needs a bucket ARN, a nonempty wildcard-free prefix ending in / and a KMS key ARN."
  }
}

variable "retention_days" {
  description = "Partition retention for this environment's security data. 365 days covers a yearly audit look-back; only effective on accounts with variable retention (Sumo Logic partition documentation)."
  type        = number
  default     = 365
  nullable    = false
  validation {
    condition     = var.retention_days >= 1 && var.retention_days <= 5000
    error_message = "retention_days must be 1-5000."
  }
}

variable "scan_interval_ms" {
  description = "S3 scan interval in milliseconds. 300000 (5 min) is the provider default and the documented typical value."
  type        = number
  default     = 300000
  nullable    = false
  validation {
    condition     = var.scan_interval_ms >= 60000
    error_message = "scan_interval_ms must be at least 60000."
  }
}

variable "notify_emails" {
  description = "Email recipients of the security monitors (PagerDuty and other webhook connections hold keys and are configured in Sumo Logic)."
  type        = list(string)
  default     = []
  nullable    = false
  validation {
    condition     = alltrue([for e in var.notify_emails : can(regex("^[^@\\s]+@[^@\\s]+\\.[a-z]{2,}$", e))])
    error_message = "notify_emails must be email addresses."
  }
}

variable "tags" {
  description = "Additional AWS tags. project, env and managed come from the root provider default_tags."
  type        = map(string)
  default     = {}
}
