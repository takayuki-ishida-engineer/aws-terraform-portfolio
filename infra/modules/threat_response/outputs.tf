output "destinations" {
  description = "Queues and topic for the security event rules. The names are fixed, so the plan knows them; the policies exist before a rule uses them."
  value = {
    intake_queue_arn       = local.queue_arns["intake"]
    dead_letter_queue_arn  = local.queue_arns["rules-dlq"]
    notification_topic_arn = local.topic_arns["people"]
  }
  depends_on = [aws_sqs_queue_policy.this, aws_sns_topic_policy.this]
}

output "responder_access" {
  description = "Resources that the responder permission set of the access root names."
  value = {
    table_arn              = local.table_arn
    action_queue_arn       = local.queue_arns["actions"]
    intake_queue_arn       = local.queue_arns["intake"]
    dead_letter_queue_arns = [local.queue_arns["actions-dlq"], local.queue_arns["intake-dlq"], local.queue_arns["rules-dlq"]]
    key_arn                = var.keys.operations
  }
}

output "configured" {
  description = "Configured facts for the readiness record. Nothing here proves a delivery or a containment."
  value = {
    enabled                     = var.enabled
    roles                       = local.role_names
    isolation_security_group_id = aws_security_group.isolation.id
    evidence_writer_role_arn    = "arn:aws:iam::${local.account}:role/${local.role_names["contain"]}"
    policy_sha256               = { for f, s in local.statements : f => sha256(jsonencode(s)) }
    limits                      = var.limits
  }
}

output "role_policies" {
  description = "Policy and boundary text by function, input of the policy readback before activation."
  value       = module.functions.policies
}
