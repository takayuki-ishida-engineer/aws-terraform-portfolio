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
    asg_names      = optional(set(string), [])
    db_identifiers = optional(set(string), [])
    approver_arns  = optional(set(string), [])
    approval_topic = optional(string)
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
}

locals {
  # Environment matrix (design value): STG and PROD require one approval before a
  # runbook changes anything; DEV runs without the approval step. The RDS-or-Aurora
  # choice follows the database matrix (DEV RDS instance, STG/PROD Aurora cluster).
  ssm_runbook_matrix = {
    dev  = { approval = false, db_kind = "instance" }
    stg  = { approval = true, db_kind = "cluster" }
    prod = { approval = true, db_kind = "cluster" }
  }
  ssm_row = local.ssm_runbook_matrix[var.scope.environment]
}

module "ssm_automation_runbooks" {
  source   = "../../../../modules/ssm_automation_runbooks"
  for_each = var.ssm_runbooks == null ? {} : { ops = var.ssm_runbooks }

  expected_scope           = { environment = var.scope.environment, partition = var.scope.partition, region = var.scope.region, account_id = var.scope.account_id }
  name_prefix              = "${var.scope.project}-${var.scope.environment}"
  asg_refresh              = length(each.value.asg_names) == 0 ? null : { asg_names = each.value.asg_names }
  db_snapshot              = length(each.value.db_identifiers) == 0 ? null : { kind = local.ssm_row.db_kind, identifiers = each.value.db_identifiers }
  approval                 = local.ssm_row.approval ? { approver_arns = each.value.approver_arns, topic_arn = each.value.approval_topic } : null
  maintenance_window_tasks = each.value.window_tasks
}

output "preimpl_ssm_runbooks" {
  value = { for k, m in module.ssm_automation_runbooks : k => { document_names = m.document_names, automation_role_arn = m.automation_role_arn, maintenance_window_task_ids = m.maintenance_window_task_ids } }
}
