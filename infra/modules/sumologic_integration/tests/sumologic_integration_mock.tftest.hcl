# Pre-implementation native test candidate (pass 11, not run). Mock providers only.
mock_provider "aws" {
  mock_data "aws_iam_policy_document" {
    defaults = { json = "{\"Version\":\"2012-10-17\",\"Statement\":[]}" }
  }
}

mock_provider "sumologic" {}

variables {
  project     = "test"
  environment = "prod"
  sumo        = { deployment = "ca", account_id = "0000000000ABCDEF" }
  cloudtrail = {
    bucket_arn  = "arn:aws:s3:::test-prod-s3-cloudtrail"
    prefix      = "AWSLogs/111111111111/CloudTrail/"
    kms_key_arn = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000001"
    region      = "ca-central-1"
  }
}

run "role_based_cloudtrail_source" {
  command = plan
  assert {
    condition     = sumologic_cloudtrail_source.this.authentication[0].type == "AWSRoleBasedAuthentication" && sumologic_cloudtrail_source.this.path[0].bucket_name == "test-prod-s3-cloudtrail"
    error_message = "The CloudTrail source uses role-based access on the trail bucket."
  }
  assert {
    condition     = sumologic_partition.security.retention_period == 365 && sumologic_partition.security.name == "test_prod_security"
    error_message = "The security partition keeps one year."
  }
  assert {
    condition     = sort(keys(sumologic_monitor.this)) == ["kms_deletion", "root_usage", "trail_tamper"]
    error_message = "Three CloudTrail monitors."
  }
}

run "rejects_unknown_deployment" {
  command = plan
  variables {
    sumo = { deployment = "mars", account_id = "0000000000ABCDEF" }
  }
  expect_failures = [var.sumo]
}
