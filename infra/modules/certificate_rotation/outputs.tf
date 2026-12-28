output "evidence_writer_role_arns" {
  description = "Roles that write receipts, input of the storage root."
  value       = [for duty in local.duties : module.functions.role_arns[duty]]
}

output "role_policies" {
  description = "Policy and boundary text by function, input of the policy readback before activation."
  value       = module.functions.policies
}

output "configured" {
  description = "Configured facts for the readiness record. Nothing here proves an issued or a used certificate."
  value = {
    enabled         = var.enabled
    parameter_names = local.parameter_names
    sections        = { for section, s in var.sections : section => { authority_arn = s.authority_arn, region = s.region, leaf_days = s.leaf_days } }
    rule_states     = { for name, rule in aws_cloudwatch_event_rule.this : name => rule.state }
  }
}
