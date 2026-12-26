locals {
  base                = "${var.scope.project}-${var.scope.environment}"
  namespace           = replace(local.base, "-", "_")
  data_stream_name    = "logs-amazon_security_lake.event-${local.namespace}"
  notification_parser = <<-JS
    function parse(notification) {
      var m = JSON.parse(notification);
      var evt = new S3EventV2();
      evt.SetS3BucketName(m.detail.bucket.name);
      evt.SetS3ObjectKey(m.detail.object.key);
      return [evt];
    }
  JS
}

resource "elasticstack_fleet_integration" "security_lake" {
  name         = "amazon_security_lake"
  version      = "2.10.1"
  skip_destroy = true
}

resource "elasticstack_fleet_agent_policy" "security_lake" {
  name                 = "${local.base}-security-lake"
  policy_id            = "${local.base}-security-lake"
  namespace            = local.namespace
  fleet_server_host_id = var.configuration.fleet_server_host_id
  data_output_id       = var.configuration.data_output_id
  sys_monitoring       = false
  monitor_logs         = false
  monitor_metrics      = false
  skip_destroy         = true
}

resource "elasticstack_fleet_integration_policy" "security_lake" {
  name                = "${local.base}-security-lake"
  namespace           = local.namespace
  agent_policy_id     = elasticstack_fleet_agent_policy.security_lake.policy_id
  integration_name    = elasticstack_fleet_integration.security_lake.name
  integration_version = elasticstack_fleet_integration.security_lake.version

  inputs = {
    "amazon_security_lake-aws-s3" = {
      enabled = true
      streams = {
        "amazon_security_lake.event" = {
          enabled = true
          vars = jsonencode({
            collect_s3_logs                  = false
            queue_url                        = var.configuration.sqs_url
            role_arn                         = var.configuration.role_arn
            external_id                      = var.configuration.external_id
            region                           = var.scope.region
            default_region                   = var.scope.region
            visibility_timeout               = "300s"
            api_timeout                      = "120s"
            number_of_workers                = 2
            decoding_batch_size              = 1
            decoding_process_parallel        = false
            preserve_original_event          = false
            preserve_duplicate_custom_fields = true
            tags                             = ["forwarded", "amazon_security_lake-event"]
            event_parsing_script             = local.notification_parser
          })
        }
      }
    }
  }
}
