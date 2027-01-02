output "workflow_arn" {
  description = "Workflow that a responder starts with operation, requester and approver."
  value       = local.machine_arns["operations"]
}

output "evidence_writer_role_arns" {
  description = "Roles that write to the evidence bucket, input of the storage root."
  value       = [for name in ["ops-report", "ops-verify"] : "arn:aws:iam::${local.account}:role/${local.prefix}-role-sec-${name}"]
}

output "direct_key_role_arns" {
  description = "Roles that call the operations key themselves, input direct_use_role_arns of the kms root (domain ops): four workflows and the function that reads the deployed policy."
  value       = [for name in ["ops-claim", "ops-export", "ops-intake", "ops-report", "ops-workflow"] : "arn:aws:iam::${local.account}:role/${local.prefix}-role-sec-${name}"]
}

output "configured" {
  description = "Configured facts for the readiness record. Nothing here proves an execution."
  value = {
    enabled          = var.enabled
    machines         = local.machine_arns
    runbooks         = { for name, row in local.catalog.runbooks : name => row.level if contains(["ssm", "function", "record"], row.kind) }
    allowed_targets  = local.allowed_targets
    baseline_sha256  = filesha256("${path.module}/../../catalog/operations-policy.json")
    catalog_sha256   = filesha256("${path.module}/../../catalog/runbooks.json")
    schedule_states  = { for name, s in aws_scheduler_schedule.this : name => s.state }
    missing_decision = sort([for name, row in local.catalog.runbooks : name if try(row.decision, null) != null && !contains(keys(var.decisions), try(coalesce(row.decision), ""))])
  }
}

output "role_policies" {
  description = "Policy and boundary text by role, input of the policy readback before activation."
  value = merge(module.functions.policies, module.policy_function.policies, { for name in keys(local.service_roles) : name => {
    policy = aws_iam_role_policy.service[name].policy, boundary = aws_iam_policy.ceiling[name].policy
  } })
}

output "definitions" {
  description = "Workflow definitions as they are deployed."
  value       = { for name, m in aws_sfn_state_machine.this : name => m.definition }
}

output "documents" {
  description = "Document text by runbook."
  value       = { for runbook, d in aws_ssm_document.this : runbook => d.content }
}
