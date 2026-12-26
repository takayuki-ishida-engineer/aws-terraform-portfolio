# Offline plan of the traffic logs with synthetic values and a mock provider.
mock_provider "aws" {}

variables {
  scope               = { project = "project", environment = "prod", partition = "aws", account_id = "000000000000", region = "ca-central-1" }
  vpc_id              = "vpc-0123456789abcdef0"
  flow_log_bucket_arn = "arn:aws:s3:::project-prod-s3-network-logs"
  query_logs          = { kms_key_arn = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000000" }
}

run "both_sources_recorded" {
  command = plan
  assert {
    condition     = aws_flow_log.this.traffic_type == "ALL" && aws_flow_log.this.log_destination == "arn:aws:s3:::project-prod-s3-network-logs/vpc" && startswith(aws_flow_log.this.log_format, "$${version} $${account-id} ")
    error_message = "Accepted and rejected flows must reach the network-logs bucket with the reviewed fields."
  }
  assert {
    condition     = output.query_log_group_name == "/project/prod/r53/queries" && aws_route53_resolver_query_log_config_association.this.resource_id == "vpc-0123456789abcdef0"
    error_message = "Resolver queries of the same VPC must be logged."
  }
}

run "other_bucket_is_refused" {
  command = plan
  variables {
    flow_log_bucket_arn = "arn:aws:s3:::project-dev-s3-network-logs"
  }
  expect_failures = [var.flow_log_bucket_arn]
}

run "short_query_retention_is_refused" {
  command = plan
  variables {
    query_logs = { retention_in_days = 7, kms_key_arn = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000000" }
  }
  expect_failures = [var.query_logs]
}
