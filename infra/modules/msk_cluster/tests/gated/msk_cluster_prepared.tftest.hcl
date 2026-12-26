# gate main.tf.json var.prepared_configuration == null
# gate main.tf.json var.schema_configuration == null
# Offline plan behind the gate. The repository keeps the gate closed.
mock_provider "aws" {}

variables {
  scope = { project = "project-b", environment = "prod", partition = "aws", account_id = "222222222222", region = "ca-central-1" }
  prepared_configuration = {
    name               = "project-b-prod-msk"
    kafka_version      = "3.9.x"
    broker_count       = 3
    instance_type      = "kafka.m7g.large"
    subnet_ids         = ["subnet-00000000000000001", "subnet-00000000000000002", "subnet-00000000000000003"]
    security_group_ids = ["sg-00000000000000001"]
    key_arn            = "arn:aws:kms:ca-central-1:222222222222:key/00000000-0000-0000-0000-000000000001"
    firehose_private   = true
    log_key_arn        = "arn:aws:kms:ca-central-1:222222222222:key/00000000-0000-0000-0000-000000000002"
  }
  schema_configuration = {
    registry_name = "project-b-prod-schemas"
    schemas = {
      orders = {
        data_format       = "JSON"
        compatibility     = "BACKWARD"
        definition        = "{\"type\":\"object\"}"
        definition_sha256 = "a2c799262a3ce3c19ef5cdd983bf3d12b43ab3c426227091b909dcb7054738c0"
        topics            = ["orders"]
      }
    }
  }
}

run "cluster_is_private_encrypted_and_logged" {
  command = plan
  assert {
    condition     = aws_msk_cluster.this["candidate"].encryption_info[0].encryption_in_transit[0].client_broker == "TLS" && aws_msk_cluster.this["candidate"].broker_node_group_info[0].connectivity_info[0].public_access[0].type == "DISABLED"
    error_message = "The cluster is private, uses TLS and IAM, writes its broker logs and admits the delivery stream only when it is selected."
  }
  assert {
    condition     = aws_msk_cluster.this["candidate"].enhanced_monitoring == "PER_TOPIC_PER_BROKER" && aws_msk_cluster.this["candidate"].logging_info[0].broker_logs[0].cloudwatch_logs[0].log_group == "/aws/msk/project-b-prod-msk"
    error_message = "The cluster is private, uses TLS and IAM, writes its broker logs and admits the delivery stream only when it is selected."
  }
  assert {
    condition     = aws_cloudwatch_log_group.broker["candidate"].kms_key_id == var.prepared_configuration.log_key_arn && length(aws_msk_cluster_policy.firehose_private) == 1 && length(aws_glue_schema.streaming) == 1
    error_message = "The cluster is private, uses TLS and IAM, writes its broker logs and admits the delivery stream only when it is selected."
  }
}

run "a_foreign_log_key_is_refused" {
  command = plan
  variables {
    prepared_configuration = {
      name               = "project-b-prod-msk"
      kafka_version      = "3.9.x"
      broker_count       = 2
      instance_type      = "kafka.m7g.large"
      subnet_ids         = ["subnet-00000000000000001", "subnet-00000000000000002"]
      security_group_ids = ["sg-00000000000000001"]
      firehose_private   = false
      log_key_arn        = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000002"
    }
  }
  expect_failures = [var.prepared_configuration]
}
