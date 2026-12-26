# gate main.tf.json var.prepared_configuration == null
# Offline plan behind the gate. The repository keeps the gate closed.
mock_provider "aws" {}

variables {
  scope = { project = "project-b", environment = "prod", partition = "aws", account_id = "222222222222", region = "ca-central-1" }
  prepared_configuration = {
    name                     = "project-b-prod-connect"
    artifact_bucket_arn      = "arn:aws:s3:::project-b-prod-artifacts"
    artifact_key             = "connect/orders-sink.zip"
    artifact_version         = "fixture-version-1"
    mcu_count                = 1
    worker_count             = 2
    approved_connect_version = "3.7.x"
    execution_role_arn       = "arn:aws:iam::222222222222:role/project-b-prod-role-connect"
    bootstrap_servers        = "b-1.fixture.c1.kafka.ca-central-1.amazonaws.com:9098,b-2.fixture.c1.kafka.ca-central-1.amazonaws.com:9098"
    subnets                  = ["subnet-00000000000000001", "subnet-00000000000000002"]
    security_groups          = ["sg-00000000000000001"]
    connector_configuration  = { "connector.class" = "io.example.OrdersSinkConnector", "tasks.max" = "2", "topics" = "orders" }
    log_key_arn              = "arn:aws:kms:ca-central-1:222222222222:key/00000000-0000-0000-0000-000000000002"
  }
}

run "connector_uses_iam_tls_and_worker_logs" {
  command = plan
  assert {
    condition     = aws_mskconnect_connector.this["candidate"].kafka_cluster_encryption_in_transit[0].encryption_type == "TLS" && aws_mskconnect_connector.this["candidate"].kafka_cluster_client_authentication[0].authentication_type == "IAM"
    error_message = "The connector signs in with IAM over TLS and its workers write their logs."
  }
  assert {
    condition     = aws_mskconnect_connector.this["candidate"].log_delivery[0].worker_log_delivery[0].cloudwatch_logs[0].log_group == "/aws/mskconnect/project-b-prod-connect" && aws_cloudwatch_log_group.worker["candidate"].retention_in_days == 90
    error_message = "The connector signs in with IAM over TLS and its workers write their logs."
  }
}

run "a_log_key_of_another_account_is_refused" {
  command = plan
  variables {
    prepared_configuration = {
      name                     = "project-b-prod-connect"
      artifact_bucket_arn      = "arn:aws:s3:::project-b-prod-artifacts"
      artifact_key             = "connect/orders-sink.zip"
      artifact_version         = "fixture-version-1"
      mcu_count                = 1
      worker_count             = 2
      approved_connect_version = "3.7.x"
      execution_role_arn       = "arn:aws:iam::222222222222:role/project-b-prod-role-connect"
      bootstrap_servers        = "b-1.fixture.c1.kafka.ca-central-1.amazonaws.com:9098,b-2.fixture.c1.kafka.ca-central-1.amazonaws.com:9098"
      subnets                  = ["subnet-00000000000000001", "subnet-00000000000000002"]
      security_groups          = ["sg-00000000000000001"]
      connector_configuration  = { "connector.class" = "io.example.OrdersSinkConnector", "tasks.max" = "2", "topics" = "orders" }
      log_key_arn              = "arn:aws:kms:ca-central-1:333333333333:key/00000000-0000-0000-0000-000000000002"
    }
  }
  expect_failures = [var.prepared_configuration]
}
