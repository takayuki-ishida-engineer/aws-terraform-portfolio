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
  description = "Whether rules, schedules and alarms run. The PROD root passes false until the separate activation step. An operation additionally needs the control record and an enabled runbook in the deployed policy."
  type        = bool
  default     = false
  nullable    = false
}

variable "artifact" {
  description = "Reviewed ZIP of ops/lambdas/approved_operations with infra/catalog/runbooks.json and without tests."
  type        = object({ s3_bucket = string, s3_key = string, s3_object_version = string })
  nullable    = false
}

variable "keys" {
  description = "Domain keys: operations (tables, topic, workflows, policy), evidence (security domain) and logs."
  type        = object({ operations = string, evidence = string, logs = string })
  nullable    = false
  validation {
    condition     = alltrue([for k in values(var.keys) : can(regex("^arn:aws:kms:${var.scope.region}:${var.scope.account_id}:key/[0-9a-f-]{36}$", k))])
    error_message = "keys must be key ARNs of the same account and Region."
  }
}

variable "evidence_bucket_name" {
  description = "Locked evidence bucket of the storage root. The verify function writes below operations/, the report workflow below reports/."
  type        = string
  nullable    = false
  validation {
    condition     = var.evidence_bucket_name == "${var.scope.project}-${var.scope.environment}-s3-evidence"
    error_message = "Evidence goes only to the evidence bucket of the same project and environment."
  }
}

variable "export_bucket_name" {
  description = "Bucket of the storage root for the exports of the operations tables."
  type        = string
  nullable    = false
  validation {
    condition     = var.export_bucket_name == "${var.scope.project}-${var.scope.environment}-s3-ops-exports"
    error_message = "Exports go only to the export bucket of the same project and environment."
  }
}

variable "request_table_arn" {
  description = "Table of the threat response module. People write requests, approvals and the control record there under their own user IDs."
  type        = string
  nullable    = false
  validation {
    condition     = var.request_table_arn == "arn:aws:dynamodb:${var.scope.region}:${var.scope.account_id}:table/${var.scope.project}-${var.scope.environment}-ddb-response"
    error_message = "request_table_arn must be the response table of the same scope."
  }
}

variable "approver_role_ids" {
  description = "Unique IDs (AROA...) of the responder roles. Requester and approver need one of them and must be two people."
  type        = set(string)
  nullable    = false
  validation {
    condition     = length(var.approver_role_ids) >= 1 && length(var.approver_role_ids) <= 3 && alltrue([for i in var.approver_role_ids : can(regex("^AROA[A-Z0-9]{12,28}$", i))])
    error_message = "Name one to three role IDs that start with AROA."
  }
}

variable "recipients" {
  description = "Subscriptions of the operations topic by label (EXTERNAL INPUT in the untracked local.auto.tfvars). An e-mail address confirms its subscription by hand."
  type        = map(object({ protocol = string, endpoint = string }))
  default     = {}
  nullable    = false
  validation {
    condition     = alltrue([for r in values(var.recipients) : contains(["email", "https"], r.protocol) && (r.protocol != "https" || startswith(r.endpoint, "https://"))])
    error_message = "recipients need protocol email or https."
  }
}

variable "event_bus_name" {
  description = "Operations bus of the eventing module. Its archive has the same name."
  type        = string
  nullable    = false
  validation {
    condition     = var.event_bus_name == "${var.scope.project}-${var.scope.environment}-eventbus-ops"
    error_message = "Use the operations bus of the same project and environment."
  }
}

variable "analyzer_arn" {
  description = "Analyzer for unused access of the threat detection module."
  type        = string
  nullable    = false
  validation {
    condition     = can(regex("^arn:aws:access-analyzer:${var.scope.region}:${var.scope.account_id}:analyzer/[A-Za-z][A-Za-z0-9_.-]{0,254}$", var.analyzer_arn))
    error_message = "analyzer_arn must be an analyzer of the same account and Region."
  }
}

variable "decisions" {
  description = "Owner decisions that a runbook of the catalog needs before it can be enabled, for example D-10 = the decision ID of the exposure closure."
  type        = map(string)
  default     = {}
  nullable    = false
  validation {
    condition     = alltrue([for name, id in var.decisions : can(regex("^D-[0-9]{2}$", name)) && can(regex("^OD-[A-Z0-9-]{3,40}$", id))])
    error_message = "decisions maps a design decision D-nn to the ID of the Owner decision OD-..."
  }
}

variable "targets" {
  description = "Exact targets by kind. An empty value disables the runbook for this kind."
  type = object({
    redrive_queues = optional(map(object({ source_arn = string, dead_letter_arn = string, key_arn = string })), {})
    functions      = optional(set(string), [])
    database       = optional(object({ identifier = string, subnet_group = string, security_group_id = string, engine = string, instance_class = string, key_arn = string }))
  })
  default  = {}
  nullable = false
  validation {
    condition = alltrue([for name, q in var.targets.redrive_queues : can(regex("^[a-z0-9-]{1,60}$", name)) && q.source_arn != q.dead_letter_arn &&
    alltrue([for a in [q.source_arn, q.dead_letter_arn] : can(regex("^arn:aws:sqs:${var.scope.region}:${var.scope.account_id}:[A-Za-z0-9_-]{1,80}([.]fifo)?$", a))])])
    error_message = "redrive_queues needs two different queues of the same account and Region."
  }
  validation {
    condition     = alltrue([for name in var.targets.functions : startswith(name, "${var.scope.project}-${var.scope.environment}-") && !strcontains(name, "-lambda-response-") && !strcontains(name, "-lambda-ops-")])
    error_message = "Only application functions of this project can be rolled back, never the functions of the response or of the operations."
  }
  validation {
    condition = var.targets.database == null ? true : (
      contains(["aurora-postgresql"], var.targets.database.engine) && can(regex("^[a-z][a-z0-9-]{0,62}$", var.targets.database.identifier)) &&
      can(regex("^sg-([0-9a-f]{8}|[0-9a-f]{17})$", var.targets.database.security_group_id)) && startswith(var.targets.database.instance_class, "db.")
    )
    error_message = "database needs an Aurora PostgreSQL cluster, its subnet group, a security group and an instance class."
  }
}

variable "existing_documents" {
  description = "Reviewed documents of the ssm_automation_runbooks module by runbook (RB-16, DB-SNAPSHOT)."
  type        = map(object({ name = string, version = string, target_parameter = string, role_arn = string, targets = set(string) }))
  default     = {}
  nullable    = false
  validation {
    condition     = length(setsubtract(keys(var.existing_documents), ["RB-16", "DB-SNAPSHOT"])) == 0 && alltrue([for d in values(var.existing_documents) : can(regex("^[1-9][0-9]{0,5}$", d.version)) && can(regex("^arn:aws:iam::${var.scope.account_id}:role/", d.role_arn))])
    error_message = "Only RB-16 and DB-SNAPSHOT come from the runbook module, each with an exact version and its own role."
  }
}

variable "other_targets" {
  description = "Targets of function runbooks that another module implements, by runbook."
  type        = map(set(string))
  default     = {}
  nullable    = false
  validation {
    condition     = length(setintersection(keys(var.other_targets), ["RB-07", "RB-13", "RB-14", "RB-16", "DB-SNAPSHOT", "EXPOSURE-CLOSURE", "EVENT-REPLAY"])) == 0
    error_message = "The targets of these runbooks have their own input."
  }
}

variable "origin_target" {
  description = "Production origin domain from the reviewed revocation configuration. Null grants no origin reads."
  type        = string
  default     = null
  validation {
    condition = var.origin_target == null ? true : (
      var.scope.environment == "prod" && length(var.origin_target) <= 253 &&
      length(split(".", var.origin_target)) > 1 && alltrue([
        for label in split(".", var.origin_target) : can(regex("^[a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?$", label))
      ])
    )
    error_message = "Use the lower-case production origin domain with valid DNS labels."
  }
}
