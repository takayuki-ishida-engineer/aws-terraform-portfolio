variable "scope" {
  description = "Owning scope from the context module. Not authentication: the root restricts its provider."
  type        = object({ project = string, environment = string, partition = string, account_id = string, region = string })
  nullable    = false
  validation {
    condition     = var.scope.partition == "aws" && contains(["dev", "stg", "prod"], var.scope.environment) && can(regex("^[a-z]([a-z0-9-]{0,8}[a-z0-9])?$", var.scope.project)) && can(regex("^[0-9]{12}$", var.scope.account_id)) && can(regex("^[a-z]{2}(-[a-z]+)+-[0-9]$", var.scope.region))
    error_message = "scope needs partition aws, environment dev, stg or prod, a project token, a 12-digit account ID and a Region name."
  }
}

variable "enabled" {
  description = "Whether queues are read, the schedule runs and alarms notify. The PROD root passes false until the separate activation step. Containment without a person additionally needs the control record in the table."
  type        = bool
  default     = false
  nullable    = false
}

variable "artifact" {
  description = "Reviewed ZIP of ops/lambdas/threat_response without its tests: bucket, key and immutable object version."
  type        = object({ s3_bucket = string, s3_key = string, s3_object_version = string })
  nullable    = false
}

variable "keys" {
  description = "Domain keys: operations (queues, topics, table), evidence (security domain) and logs."
  type        = object({ operations = string, evidence = string, logs = string })
  nullable    = false
  validation {
    condition     = alltrue([for k in values(var.keys) : can(regex("^arn:aws:kms:${var.scope.region}:${var.scope.account_id}:key/[0-9a-f-]{36}$", k))])
    error_message = "keys must be key ARNs of the same account and Region."
  }
}

variable "evidence_bucket_name" {
  description = "Locked evidence bucket of the storage root. Its only writer must be the role of the contain function."
  type        = string
  nullable    = false
  validation {
    condition     = var.evidence_bucket_name == "${var.scope.project}-${var.scope.environment}-s3-evidence"
    error_message = "Evidence goes only to the evidence bucket of the same project and environment."
  }
}

variable "targets" {
  description = <<-EOT
    What the response may touch, and what it never touches.
    An instance or scaling group must also carry the tag response = isolate. A role must have one
    of boundary_arns. protected names are refused in code and, for roles, by an explicit deny.
    known_user_names: IAM users of an accepted process; their keys always wait for a person.
    scheduled_instance_ids: instances that a schedule starts and stops.
  EOT
  type = object({
    vpc_id                 = string
    boundary_arns          = set(string)
    firewall_arn           = optional(string)
    protected_role_names   = set(string)
    protected_user_names   = optional(set(string), [])
    known_user_names       = optional(set(string), [])
    protected_instance_ids = optional(set(string), [])
    scheduled_instance_ids = optional(set(string), [])
  })
  nullable = false
  validation {
    condition     = can(regex("^vpc-([0-9a-f]{8}|[0-9a-f]{17})$", var.targets.vpc_id)) && length(var.targets.boundary_arns) >= 1 && alltrue([for a in var.targets.boundary_arns : can(regex("^arn:aws:iam::${var.scope.account_id}:policy/${var.scope.project}-${var.scope.environment}-policy-boundary-(workload|controller)$", a))])
    error_message = "targets needs the workload VPC and the workload or controller boundary of the same project and environment."
  }
  validation {
    condition     = length(var.targets.protected_role_names) >= 2 && alltrue([for n in var.targets.protected_role_names : can(regex("^[A-Za-z0-9+=,.@_-]{3,64}$", n))])
    error_message = "Name at least the deployment role and the recovery role as protected."
  }
  validation {
    condition     = var.targets.firewall_arn == null || can(regex("^arn:aws:network-firewall:${var.scope.region}:${var.scope.account_id}:firewall/[A-Za-z0-9-]{1,128}$", var.targets.firewall_arn))
    error_message = "firewall_arn must be a firewall of the same account and Region."
  }
}

variable "approver_role_ids" {
  description = "Unique IDs (AROA...) of the responder roles that IAM Identity Center created. The user ID of a session starts with this ID."
  type        = set(string)
  nullable    = false
  validation {
    condition     = length(var.approver_role_ids) >= 1 && length(var.approver_role_ids) <= 3 && alltrue([for i in var.approver_role_ids : can(regex("^AROA[A-Z0-9]{12,28}$", i))])
    error_message = "Name one to three role IDs that start with AROA."
  }
}

variable "limits" {
  description = <<-EOT
    Limits of the decision. The functions check the same ranges again and stop on a wrong value.
    approval_seconds: validity of the single approval that the decision side issues.
    answer_seconds: time for a person before the second contact is told. It never starts an action.
    rounds: how often an expired approval may be issued again after a new look at the facts.
  EOT
  type = object({
    version               = string
    automatic_actions     = optional(set(string), ["disable_access_key", "deny_instance_session", "isolate_instance"])
    window_seconds        = optional(number, 3600)
    clock_skew_seconds    = optional(number, 120)
    minimum_healthy_peers = optional(number, 2)
    approval_seconds      = optional(number, 300)
    automatic_per_hour    = optional(number, 3)
    answer_seconds        = optional(number, 900)
    rounds                = optional(number, 2)
  })
  nullable = false
  validation {
    condition = (
      length(setsubtract(var.limits.automatic_actions, ["disable_access_key", "deny_instance_session", "isolate_instance"])) == 0 &&
      var.limits.approval_seconds >= 1 && var.limits.approval_seconds <= 900 && var.limits.minimum_healthy_peers >= 1 &&
      var.limits.automatic_per_hour >= 0 && var.limits.automatic_per_hour <= 10 && var.limits.window_seconds >= 300 && var.limits.window_seconds <= 86400 &&
      var.limits.answer_seconds >= 300 && var.limits.answer_seconds <= 3600 && contains([1, 2], var.limits.rounds) &&
      var.limits.clock_skew_seconds >= 0 && var.limits.clock_skew_seconds <= 300 && can(regex("^[A-Za-z0-9._-]{1,40}$", var.limits.version))
    )
    error_message = "limits are outside the reviewed ranges. Revoking all sessions of a role is never automatic."
  }
}

variable "forwarded_rules" {
  description = "Keys of the security event rules with a forwarding copy in us-east-1 (output of security_event_rules). The watch function reads their failure metric there."
  type        = set(string)
  default     = []
  nullable    = false
  validation {
    condition     = length(var.forwarded_rules) <= 20 && alltrue([for r in var.forwarded_rules : can(regex("^[a-z][a-z0-9-]{1,40}$", r))])
    error_message = "forwarded_rules needs up to 20 rule keys."
  }
}

variable "reserved_concurrency" {
  description = "Reserved concurrency per function, so that a flood of other functions cannot stop the response. Null leaves the shared pool."
  type        = object({ decide = optional(number, 5), contain = optional(number, 2), watch = optional(number, 1) })
  default     = {}
  nullable    = false
}

variable "recipients" {
  description = "Subscriptions by label (EXTERNAL INPUT in the untracked local.auto.tfvars). Each topic needs its own group of people."
  type        = map(object({ topic = string, protocol = string, endpoint = string }))
  default     = {}
  nullable    = false
  validation {
    condition     = alltrue([for r in values(var.recipients) : contains(["people", "escalation"], r.topic) && contains(["email", "https"], r.protocol) && (r.protocol != "https" || startswith(r.endpoint, "https://"))])
    error_message = "recipients need topic people or escalation and protocol email or https."
  }
}
