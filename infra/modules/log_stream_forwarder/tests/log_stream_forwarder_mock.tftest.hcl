# Pre-implementation native test candidate (not run). Mock provider only; synthetic
# ARNs in account 000000000000. No secret value is used.
mock_provider "aws" {}

variables {
  name_prefix            = "test-dev"
  purpose                = "siem"
  expected_scope         = { account_id = "000000000000", region = "ca-central-1" }
  destination_secret_arn = "arn:aws:secretsmanager:ca-central-1:000000000000:secret:test-dev/siem/hec-AbCdEf"
  backup_bucket_arn      = "arn:aws:s3:::test-dev-s3-delivery-failures"
  kms_key_arn            = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000000"
}

run "splunk_destination" {
  command = plan
  variables {
    destination = "splunk"
    splunk      = { hec_endpoint = "https://hec.example.invalid:443" }
    log_group_subscriptions = {
      eks = { log_group_name = "/aws/eks/test-dev-eks/cluster" }
    }
  }

  assert {
    condition     = aws_kinesis_firehose_delivery_stream.this.name == "test-dev-firehose-siem" && aws_kinesis_firehose_delivery_stream.this.destination == "splunk"
    error_message = "Stream name and destination must follow the selection."
  }
  assert {
    condition     = one(aws_kinesis_firehose_delivery_stream.this.splunk_configuration).s3_backup_mode == "FailedEventsOnly" && one(one(aws_kinesis_firehose_delivery_stream.this.splunk_configuration).secrets_manager_configuration).enabled == true
    error_message = "Splunk delivery must read the token from Secrets Manager and back up failed events."
  }
  assert {
    condition     = one(aws_kinesis_firehose_delivery_stream.this.splunk_configuration).hec_token == null
    error_message = "No HEC token may be configured through Terraform."
  }
  assert {
    condition     = one(aws_kinesis_firehose_delivery_stream.this.server_side_encryption).key_type == "CUSTOMER_MANAGED_CMK"
    error_message = "Stream SSE must use the customer managed key."
  }
  assert {
    condition     = length(aws_iam_role.logs) == 1 && length(aws_cloudwatch_log_subscription_filter.source) == 1
    error_message = "Subscriptions must create one CloudWatch Logs role and one filter per log group."
  }
}

run "http_endpoint_destination" {
  command = plan
  variables {
    destination   = "http_endpoint"
    http_endpoint = { url = "https://intake.example.invalid/v1/input", name = "vendor" }
  }
  assert {
    condition     = length(aws_kinesis_firehose_delivery_stream.this.http_endpoint_configuration) == 1 && length(aws_kinesis_firehose_delivery_stream.this.splunk_configuration) == 0 && one(aws_kinesis_firehose_delivery_stream.this.http_endpoint_configuration).access_key == null
    error_message = "HTTP endpoint delivery must not carry an access key in configuration."
  }
  assert {
    condition     = length(aws_iam_role.logs) == 0
    error_message = "No subscription role without subscriptions."
  }
}

run "rejects_query_string_credentials" {
  command = plan
  variables {
    destination   = "http_endpoint"
    http_endpoint = { url = "https://intake.example.invalid/receiver?token=x", name = "vendor" }
  }
  expect_failures = [var.http_endpoint]
}

run "rejects_mismatched_configuration" {
  command = plan
  variables {
    destination   = "splunk"
    http_endpoint = { url = "https://intake.example.invalid/v1/input", name = "vendor" }
  }
  expect_failures = [aws_kinesis_firehose_delivery_stream.this]
}

run "opensearch_serverless_destination" {
  command = plan
  # The role policy embeds the delivery log group ARN; give it a plan-time value.
  override_resource {
    target          = aws_cloudwatch_log_group.firehose
    override_during = plan
    values = {
      arn = "arn:aws:logs:ca-central-1:000000000000:log-group:/aws/kinesisfirehose/test-dev-firehose-logs"
    }
  }
  variables {
    purpose                = "logs"
    destination            = "opensearchserverless"
    destination_secret_arn = null
    opensearch_serverless = {
      collection_arn      = "arn:aws:aoss:ca-central-1:000000000000:collection/abcdefghij0123456789"
      collection_endpoint = "https://abcdefghij0123456789.ca-central-1.aoss.amazonaws.com"
      index_name          = "application-logs"
      subnet_ids          = ["subnet-0123456789abcdef0", "subnet-0123456789abcdef1"]
      security_group_ids  = ["sg-0123456789abcdef0"]
    }
  }
  assert {
    condition     = length(aws_kinesis_firehose_delivery_stream.this.opensearchserverless_configuration) == 1 && one(aws_kinesis_firehose_delivery_stream.this.opensearchserverless_configuration).index_name == "application-logs"
    error_message = "OpenSearch Serverless delivery must target the configured index."
  }
  assert {
    condition     = length(one(aws_kinesis_firehose_delivery_stream.this.opensearchserverless_configuration).vpc_config) == 1
    error_message = "Delivery to the private collection must use Firehose VPC delivery."
  }
  assert {
    condition     = !strcontains(aws_iam_role_policy.firehose.policy, "secretsmanager:GetSecretValue") && strcontains(aws_iam_role_policy.firehose.policy, "aoss:APIAccessAll")
    error_message = "IAM authentication replaces the destination secret."
  }
}

run "rejects_secret_with_opensearch_serverless" {
  command = plan
  variables {
    destination = "opensearchserverless"
    opensearch_serverless = {
      collection_arn      = "arn:aws:aoss:ca-central-1:000000000000:collection/abcdefghij0123456789"
      collection_endpoint = "https://abcdefghij0123456789.ca-central-1.aoss.amazonaws.com"
      index_name          = "application-logs"
      subnet_ids          = ["subnet-0123456789abcdef0"]
      security_group_ids  = ["sg-0123456789abcdef0"]
    }
  }
  expect_failures = [aws_kinesis_firehose_delivery_stream.this]
}

run "rejects_public_collection_endpoint_form" {
  command = plan
  variables {
    destination            = "opensearchserverless"
    destination_secret_arn = null
    opensearch_serverless = {
      collection_arn      = "arn:aws:aoss:ca-central-1:000000000000:collection/abcdefghij0123456789"
      collection_endpoint = "http://abcdefghij0123456789.ca-central-1.aoss.amazonaws.com"
      index_name          = "application-logs"
      subnet_ids          = ["subnet-0123456789abcdef0"]
      security_group_ids  = ["sg-0123456789abcdef0"]
    }
  }
  expect_failures = [var.opensearch_serverless]
}
