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
  description = "<project>-<env> prefix. Documents are <name_prefix>-ssm-<purpose>; the role is <name_prefix>-role-ssm-automation."
  type        = string
  validation {
    condition     = can(regex("^[a-z][a-z0-9-]{1,30}-(dev|stg|prod)$", var.name_prefix)) && !can(regex("^(aws|amazon|amzn)", var.name_prefix))
    error_message = "name_prefix must be <project>-<env> in lowercase with hyphens, and SSM document names cannot start with aws, amazon or amzn."
  }
}

variable "asg_refresh" {
  description = "Rolling instance refresh runbook for the EC2 service Auto Scaling groups (AMI rollout after a Packer build). asg_names are the only groups the role may refresh."
  type = object({
    asg_names               = set(string)
    asg_arn                 = optional(string)
    desired_launch_template = optional(object({ id = string, current_version = number, desired_version = number }))
    min_healthy_percentage  = optional(number, 90)
    instance_warmup         = optional(number, 300)
  })
  default = null
  validation {
    condition     = var.asg_refresh == null || (length(try(var.asg_refresh.asg_names, [])) > 0 && alltrue([for n in try(var.asg_refresh.asg_names, []) : can(regex("^[A-Za-z0-9._-]{1,255}$", n))]))
    error_message = "asg_refresh.asg_names must name at least one Auto Scaling group (no wildcard)."
  }
  validation {
    condition     = var.asg_refresh == null || (try(var.asg_refresh.min_healthy_percentage, 90) >= 50 && try(var.asg_refresh.min_healthy_percentage, 90) <= 100)
    error_message = "min_healthy_percentage must be 50-100 so a refresh never drops below half capacity."
  }
}

variable "db_snapshot" {
  description = "Manual pre-change snapshot runbook (before maintenance or engine upgrade). kind = instance (RDS) or cluster (Aurora); identifiers are the only databases the role may snapshot."
  type = object({
    kind         = string
    identifiers  = set(string)
    resource_arn = optional(string)
  })
  default = null
  validation {
    condition     = var.db_snapshot == null || (contains(["instance", "cluster"], try(var.db_snapshot.kind, "")) && length(try(var.db_snapshot.identifiers, [])) > 0)
    error_message = "db_snapshot.kind must be instance or cluster with at least one identifier."
  }
}

variable "approval" {
  description = "Optional manual approval step (aws:approve) before each runbook changes anything. approvers are IAM principal ARNs; the topic notifies them. null skips the step (DEV)."
  type = object({
    approver_arns     = set(string)
    topic_arn         = string
    minimum_approvals = optional(number, 1)
  })
  default = null
  validation {
    condition     = var.approval == null || (length(try(var.approval.approver_arns, [])) >= try(var.approval.minimum_approvals, 1) && can(regex("^arn:aws:sns:${var.expected_scope.region}:${var.expected_scope.account_id}:[A-Za-z0-9_-]+$", try(var.approval.topic_arn, ""))))
    error_message = "approval needs at least minimum_approvals approver ARNs and a same-account, same-Region SNS topic."
  }
}

variable "maintenance_window_tasks" {
  description = "Optional registration of a runbook (asg-refresh or db-snapshot) as an AUTOMATION task in an existing maintenance window (ssm_operations owns the window)."
  type = map(object({
    runbook   = string
    window_id = string
    priority  = optional(number, 1)
    target    = string
  }))
  default = {}
  validation {
    condition     = alltrue([for k, t in var.maintenance_window_tasks : contains(["asg-refresh", "db-snapshot"], t.runbook) && can(regex("^mw-[0-9a-f]{17}$", t.window_id))])
    error_message = "runbook must be asg-refresh or db-snapshot and window_id an mw- ID."
  }
}

variable "prepared_mode" {
  type     = bool
  default  = false
  nullable = false

  validation {
    condition     = !var.prepared_mode
    error_message = "Prepared runbooks remain closed pending separate adoption."
  }

  validation {
    condition = !var.prepared_mode ? (
      try(var.asg_refresh.asg_arn, null) == null && try(var.asg_refresh.desired_launch_template, null) == null &&
      try(var.db_snapshot.resource_arn, null) == null
      ) : try(
      var.expected_scope.region == "ca-central-1" && length(var.maintenance_window_tasks) == 0 &&
      (var.asg_refresh != null || var.db_snapshot != null) &&
      (var.asg_refresh == null ? true : (
        can(regex("^arn:aws:autoscaling:${var.expected_scope.region}:${var.expected_scope.account_id}:autoScalingGroup:[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}:autoScalingGroupName/[A-Za-z0-9_.-]{1,255}$", var.asg_refresh.asg_arn)) &&
        var.asg_refresh.asg_names == toset([basename(var.asg_refresh.asg_arn)]) &&
        can(regex("^lt-([0-9a-f]{8}|[0-9a-f]{17})$", var.asg_refresh.desired_launch_template.id)) &&
        var.asg_refresh.desired_launch_template.current_version != var.asg_refresh.desired_launch_template.desired_version &&
        alltrue([for v in [var.asg_refresh.desired_launch_template.current_version, var.asg_refresh.desired_launch_template.desired_version] : v > 0 && v == floor(v)])
      )) &&
      (var.db_snapshot == null ? true : (
        var.db_snapshot.kind == (var.expected_scope.environment == "dev" ? "instance" : "cluster") &&
        can(regex("^[A-Za-z][A-Za-z0-9-]{0,62}$", one(var.db_snapshot.identifiers))) &&
        !endswith(one(var.db_snapshot.identifiers), "-") && !strcontains(one(var.db_snapshot.identifiers), "--") &&
        length(one(var.db_snapshot.identifiers)) <= (var.db_snapshot.kind == "cluster" ? 23 : 207) &&
        var.db_snapshot.resource_arn == "arn:aws:rds:${var.expected_scope.region}:${var.expected_scope.account_id}:${var.db_snapshot.kind == "cluster" ? "cluster" : "db"}:${one(var.db_snapshot.identifiers)}"
      )) &&
      (var.expected_scope.environment == "dev" ? var.approval == null : (
        var.approval.minimum_approvals == 1 && length(var.approval.approver_arns) >= 1 && length(var.approval.approver_arns) <= 10 &&
        alltrue([for arn in var.approval.approver_arns : can(regex("^arn:aws:iam::${var.expected_scope.account_id}:role/([A-Za-z0-9+=,.@_-]+/)*[A-Za-z0-9+=,.@_-]{1,64}$", arn))]) &&
        can(regex("^arn:aws:sns:${var.expected_scope.region}:${var.expected_scope.account_id}:Automation[A-Za-z0-9_-]{0,246}$", var.approval.topic_arn))
      )), false
    )
    error_message = "Keep legacy and prepared inputs separate. Require exact prepared targets, versions and approvals without maintenance tasks."
  }
}

variable "permissions_boundary_arn" {
  description = "Permissions boundary of the automation role (class service of the permissions_boundaries module). Null keeps the role without a ceiling."
  type        = string
  default     = null
  validation {
    condition     = var.permissions_boundary_arn == null ? true : can(regex("^arn:aws:iam::[0-9]{12}:policy/[A-Za-z0-9+=,.@_/-]+$", var.permissions_boundary_arn))
    error_message = "permissions_boundary_arn must be a customer managed policy ARN."
  }
}
