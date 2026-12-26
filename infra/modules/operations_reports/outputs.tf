output "reports" {
  description = "Names for the readback and roles that other owners must admit: ops-summary on the topic, image-impact on the failure queue."
  value = {
    schedules = { for k, r in aws_cloudwatch_event_rule.schedule : k => r.state }
    role_arns = module.functions.role_arns
    policies  = module.functions.policies
  }
}
