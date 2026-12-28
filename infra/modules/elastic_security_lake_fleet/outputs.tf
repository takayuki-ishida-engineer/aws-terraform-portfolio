output "data_stream_name" {
  value      = local.data_stream_name
  depends_on = [elasticstack_fleet_integration.security_lake, elasticstack_fleet_integration_policy.security_lake]
}

output "package_version" {
  value = elasticstack_fleet_integration.security_lake.version
}

output "agent_policy_id" {
  value = elasticstack_fleet_agent_policy.security_lake.policy_id
}

output "integration_policy_id" {
  value = elasticstack_fleet_integration_policy.security_lake.id
}

output "index_template_name" {
  value      = "logs-amazon_security_lake.event"
  depends_on = [elasticstack_fleet_integration.security_lake, elasticstack_fleet_integration_policy.security_lake]
}

output "security_lake_ingestion_candidate" {
  value = {
    scope                 = var.scope
    subscriber_id         = var.configuration.subscriber_id
    subscriber_arn        = var.configuration.subscriber_arn
    role_arn              = var.configuration.role_arn
    sqs_arn               = var.configuration.sqs_arn
    sqs_url               = var.configuration.sqs_url
    source_names          = sort(tolist(var.configuration.source_names))
    source_version        = "2.0"
    namespace             = local.namespace
    fleet_server_host_id  = var.configuration.fleet_server_host_id
    data_output_id        = var.configuration.data_output_id
    parser_sha256         = sha256(local.notification_parser)
    data_stream_name      = local.data_stream_name
    package_version       = elasticstack_fleet_integration.security_lake.version
    agent_policy_id       = elasticstack_fleet_agent_policy.security_lake.policy_id
    integration_policy_id = elasticstack_fleet_integration_policy.security_lake.id
    status                = "NOT_READY"
  }
}
