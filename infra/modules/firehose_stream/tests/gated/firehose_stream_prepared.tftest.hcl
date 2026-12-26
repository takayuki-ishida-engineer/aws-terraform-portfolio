# gate main.tf.json var.prepared_configuration == null
# Offline plan behind the gate. The repository keeps the gate closed.
mock_provider "aws" {}

variables {
  scope = { project = "project-b", environment = "prod", partition = "aws", account_id = "222222222222", region = "ca-central-1" }
  prepared_configuration = {
    name                 = "project-b-prod-firehose-orders"
    bucket_arn           = "arn:aws:s3:::project-b-prod-data-raw"
    role_arn             = "arn:aws:iam::222222222222:role/project-b-prod-role-firehose-destination"
    source_role_arn      = "arn:aws:iam::222222222222:role/project-b-prod-role-firehose-source"
    key_arn              = "arn:aws:kms:ca-central-1:222222222222:key/00000000-0000-0000-0000-000000000001"
    msk_cluster_arn      = "arn:aws:kafka:ca-central-1:222222222222:cluster/project-b-prod-msk/00000000-0000-0000-0000-000000000001-1"
    topic_name           = "orders"
    prefix               = "raw/orders/"
    error_prefix         = "failed/orders/"
    private_connectivity = true
    cluster_policy_bound = true
    log_key_arn          = "arn:aws:kms:ca-central-1:222222222222:key/00000000-0000-0000-0000-000000000002"
  }
}

run "stream_reads_privately_and_reports_failures" {
  command = plan
  assert {
    condition     = aws_kinesis_firehose_delivery_stream.this["candidate"].msk_source_configuration[0].authentication_configuration[0].connectivity == "PRIVATE" && aws_kinesis_firehose_delivery_stream.this["candidate"].extended_s3_configuration[0].kms_key_arn == var.prepared_configuration.key_arn
    error_message = "The stream reads the topic privately, encrypts its objects and logs a failed delivery."
  }
  assert {
    condition     = aws_kinesis_firehose_delivery_stream.this["candidate"].extended_s3_configuration[0].cloudwatch_logging_options[0].enabled && aws_cloudwatch_log_stream.delivery["candidate"].log_group_name == "/aws/kinesisfirehose/project-b-prod-firehose-orders"
    error_message = "The stream reads the topic privately, encrypts its objects and logs a failed delivery."
  }
}
