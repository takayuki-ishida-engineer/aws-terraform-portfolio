# Pre-implementation (local branch asset, pass 9): SSM Automation runbooks
# (infra/modules/ssm_automation_runbooks) next to this root's Step Functions and
# AppConfig drafts. Design page 1, Operations & Recovery: "SSM Automation / Maintenance
# Windows (CD)", "IAM / approval gated. Actual execution blocked."
#
# M2a: ssm_runbooks must stay null, so nothing is created and the Closed Draft
# activation of this root (configuration = null) is unchanged.

variable "ssm_runbooks" {
  description = "Runbook targets (ASG names, database identifiers), approvers and maintenance window IDs. Environment inputs; never invented."
  type = object({
    asg_refresh_version = optional(object({ current_version = number, desired_version = number, evidence_sha256 = string }))
    asg_names           = optional(set(string), [])
    db_identifiers      = optional(set(string), [])
    approver_arns       = optional(set(string), [])
    approval_topic      = optional(string)
    window_tasks = optional(map(object({
      runbook   = string
      window_id = string
      target    = string
    })), {})
  })
  default = null

  validation {
    condition     = var.ssm_runbooks == null
    error_message = "M2a draft only. ssm_runbooks must remain null until activation of the ops-automation root is separately approved."
  }
  validation {
    condition = var.ssm_runbooks == null ? true : try(
      local.operations_scope_valid && var.configuration == null && length(var.ssm_runbooks.window_tasks) == 0 &&
      length(var.ssm_runbooks.asg_names) + length(var.ssm_runbooks.db_identifiers) > 0 &&
      (length(var.ssm_runbooks.asg_names) == 0 ? var.ssm_runbooks.asg_refresh_version == null : (
        var.ssm_runbooks.asg_names == toset([basename(var.operations_ec2_reference.asg_arn)]) &&
        can(regex("^[a-f0-9]{64}$", var.ssm_runbooks.asg_refresh_version.evidence_sha256)) &&
        var.ssm_runbooks.asg_refresh_version.current_version != var.ssm_runbooks.asg_refresh_version.desired_version &&
        alltrue([for version in [var.ssm_runbooks.asg_refresh_version.current_version, var.ssm_runbooks.asg_refresh_version.desired_version] :
        version > 0 && floor(version) == version])
      )) &&
      (length(var.ssm_runbooks.db_identifiers) == 0 ? true : (
        var.ssm_runbooks.db_identifiers == toset([split(":", var.operations_database_reference.backup_target.resource_arn)[6]]) &&
        split(":", var.operations_database_reference.backup_target.resource_arn)[5] == (local.ssm_row.db_kind == "cluster" ? "cluster" : "db") &&
        length(one(var.ssm_runbooks.db_identifiers)) <= (local.ssm_row.db_kind == "cluster" ? 23 : 207)
      )) &&
      (local.ssm_row.approval ? (
        var.ssm_runbooks.approver_arns == var.operations_approval_reference.approver_arns &&
        var.ssm_runbooks.approval_topic == var.operations_approval_reference.topic_arn
      ) : length(var.ssm_runbooks.approver_arns) == 0 && var.ssm_runbooks.approval_topic == null), false
    )
    error_message = "Require exact producer targets, immutable numeric template versions, environment-specific native approval and no direct tasks."
  }
}

locals {
  # Environment matrix (design value): STG and PROD require one approval before a
  # runbook changes anything; DEV omits only the native step, retaining O4. The RDS-or-Aurora
  # choice follows the database matrix (DEV RDS instance, STG/PROD Aurora cluster).
  ssm_runbook_matrix = {
    dev  = { approval = false, db_kind = "instance" }
    stg  = { approval = true, db_kind = "cluster" }
    prod = { approval = true, db_kind = "cluster" }
  }
  ssm_row = local.ssm_runbook_matrix[var.scope.environment]
}

module "ssm_automation_runbooks" {
  source                   = "../../../../modules/ssm_automation_runbooks"
  for_each                 = var.ssm_runbooks == null ? {} : { ops = var.ssm_runbooks }
  permissions_boundary_arn = try(var.role_boundaries.service, null)

  expected_scope = { environment = var.scope.environment, partition = var.scope.partition, region = var.scope.region, account_id = var.scope.account_id }
  name_prefix    = "${var.scope.project}-${var.scope.environment}"
  # From each.key, so that a static validation without an instance leaves the closed module gate alone.
  prepared_mode = each.key == "ops"
  asg_refresh = length(each.value.asg_names) == 0 ? null : {
    asg_names = each.value.asg_names
    asg_arn   = var.operations_ec2_reference.asg_arn
    desired_launch_template = {
      id              = var.operations_ec2_reference.launch_template_id
      current_version = each.value.asg_refresh_version.current_version
      desired_version = each.value.asg_refresh_version.desired_version
    }
  }
  db_snapshot              = length(each.value.db_identifiers) == 0 ? null : { kind = local.ssm_row.db_kind, identifiers = each.value.db_identifiers, resource_arn = var.operations_database_reference.backup_target.resource_arn }
  approval                 = local.ssm_row.approval ? { approver_arns = each.value.approver_arns, topic_arn = each.value.approval_topic } : null
  maintenance_window_tasks = {}
}

output "preimpl_ssm_runbooks" {
  value = { for k, m in module.ssm_automation_runbooks : k => { document_names = m.document_names, automation_role_arn = m.automation_role_arn, maintenance_window_task_ids = m.maintenance_window_task_ids } }
}
