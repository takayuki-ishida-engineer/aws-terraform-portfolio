output "messaging" {
  description = "Topic and queues. redrive has the shape of the target input of the approved operations (RB-07)."
  value = {
    topic_arn = local.topic
    queues    = { for k, name in local.names : k => { arn = "arn:aws:sqs:${local.base}:${name}", name = name } }
    redrive   = { for k, name in local.names : k => { source_arn = "arn:aws:sqs:${local.base}:${name}", dead_letter_arn = "arn:aws:sqs:${local.base}:${name}-dlq", key_arn = var.operations_key_arn } }
    schedules = { for k, s in aws_scheduler_schedule.this : k => s.state }
  }
}

output "access" {
  description = "Entries for the input data_access of the module workload_identity: a consumer takes its own queue, a publisher the topic."
  value = {
    queues = { for k, name in local.names : k => { arn = "arn:aws:sqs:${local.base}:${name}", kms_key_arn = var.operations_key_arn } }
    topics = { (var.purpose) = { arn = local.topic, kms_key_arn = var.operations_key_arn } }
  }
}
