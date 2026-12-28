# gate main.tf.json var.prepared_configuration == null
# Offline plan behind the gate. The repository keeps the gate closed.
mock_provider "aws" {}

variables {
  scope          = { project = "project-b", environment = "prod", partition = "aws", account_id = "222222222222", region = "ca-central-1" }
  flink_artifact = { artifact_bucket_arn = "arn:aws:s3:::project-b-prod-artifacts", artifact_key = "flink/orders.jar", artifact_version = "fixture-version-1" }
  prepared_configuration = {
    name                = "project-b-prod-orders"
    runtime             = "FLINK-2_2"
    role_arn            = "arn:aws:iam::222222222222:role/project-b-prod-role-flink"
    artifact_bucket_arn = "arn:aws:s3:::project-b-prod-artifacts"
    artifact_key        = "flink/orders.jar"
    artifact_version    = "fixture-version-1"
    subnet_ids          = ["subnet-00000000000000001", "subnet-00000000000000002"]
    security_group_ids  = ["sg-00000000000000001"]
    bootstrap_servers   = "b-1.fixture.c1.kafka.ca-central-1.amazonaws.com:9098,b-2.fixture.c1.kafka.ca-central-1.amazonaws.com:9098"
    topics              = ["orders", "refunds"]
    sink_bucket_arn     = "arn:aws:s3:::project-b-prod-data-processed"
    sink_prefix         = "orders/"
    key_arn             = "arn:aws:kms:ca-central-1:222222222222:key/00000000-0000-0000-0000-000000000001"
    log_key_arn         = "arn:aws:kms:ca-central-1:222222222222:key/00000000-0000-0000-0000-000000000002"
  }
}

run "job_receives_its_route_and_writes_logs" {
  command = plan
  assert {
    condition     = one([for g in aws_kinesisanalyticsv2_application.this["candidate"].application_configuration[0].environment_properties[0].property_group : g.property_map["sink.path"]]) == "s3://project-b-prod-data-processed/orders/"
    error_message = "The job gets brokers, topics and sink as runtime properties, keeps snapshots, writes its log and does not start by itself."
  }
  assert {
    condition     = one([for g in aws_kinesisanalyticsv2_application.this["candidate"].application_configuration[0].environment_properties[0].property_group : g.property_map["topics"]]) == "orders,refunds"
    error_message = "The job gets brokers, topics and sink as runtime properties, keeps snapshots, writes its log and does not start by itself."
  }
  assert {
    condition     = aws_kinesisanalyticsv2_application.this["candidate"].start_application == false && aws_kinesisanalyticsv2_application.this["candidate"].application_configuration[0].application_snapshot_configuration[0].snapshots_enabled && length(aws_kinesisanalyticsv2_application.this["candidate"].cloudwatch_logging_options) == 1
    error_message = "The job gets brokers, topics and sink as runtime properties, keeps snapshots, writes its log and does not start by itself."
  }
}

run "a_log_key_of_another_account_is_refused" {
  command = plan
  variables {
    prepared_configuration = {
      name                = "project-b-prod-orders"
      runtime             = "FLINK-2_2"
      role_arn            = "arn:aws:iam::222222222222:role/project-b-prod-role-flink"
      artifact_bucket_arn = "arn:aws:s3:::project-b-prod-artifacts"
      artifact_key        = "flink/orders.jar"
      artifact_version    = "fixture-version-1"
      subnet_ids          = ["subnet-00000000000000001", "subnet-00000000000000002"]
      security_group_ids  = ["sg-00000000000000001"]
      bootstrap_servers   = "b-1.fixture.c1.kafka.ca-central-1.amazonaws.com:9098,b-2.fixture.c1.kafka.ca-central-1.amazonaws.com:9098"
      topics              = ["orders", "refunds"]
      sink_bucket_arn     = "arn:aws:s3:::project-b-prod-data-processed"
      sink_prefix         = "orders/"
      key_arn             = "arn:aws:kms:ca-central-1:222222222222:key/00000000-0000-0000-0000-000000000001"
      log_key_arn         = "arn:aws:kms:ca-central-1:333333333333:key/00000000-0000-0000-0000-000000000002"
    }
  }
  expect_failures = [var.prepared_configuration]
}
