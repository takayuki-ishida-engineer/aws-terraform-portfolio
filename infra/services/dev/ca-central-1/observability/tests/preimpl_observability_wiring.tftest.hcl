# Pre-implementation native test candidate (not run): the observability unit wiring
# stays inert under the M2a rule.
mock_provider "aws" {}

variables {
  scope = {
    project     = "project"
    environment = "dev"
    partition   = "aws"
    account_id  = "000000000000"
    region      = "ca-central-1"
  }
}

run "units_inert_by_default" {
  command = plan
  assert {
    condition     = alltrue([for v in values(output.observability_units_candidate) : length(v) == 0])
    error_message = "No observability unit may be created while its input is null."
  }
}

run "cloudwatch_addon_refused" {
  command = plan
  variables {
    cloudwatch_observability_addon = { addon_version = "v4.0.0-eksbuild.1" }
  }
  expect_failures = [var.cloudwatch_observability_addon]
}

run "log_forwarder_refused" {
  command = plan
  variables {
    log_stream_forwarder = {
      siem = {
        destination            = "splunk"
        splunk                 = { hec_endpoint = "https://hec.example.invalid:443" }
        destination_secret_arn = "arn:aws:secretsmanager:ca-central-1:000000000000:secret:/project/dev/firehose/splunk-AbCdEf"
        backup_bucket_arn      = "arn:aws:s3:::project-dev-s3-firehose-backup"
        kms_key_arn            = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000004"
      }
    }
  }
  expect_failures = [var.log_stream_forwarder]
}

run "log_analytics_collection_refused" {
  command = plan
  variables {
    log_analytics_collection = {
      kms_key_arn = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000005"
      network = {
        vpc_id                             = "vpc-0123456789abcdef0"
        subnet_ids                         = ["subnet-0123456789abcdef0", "subnet-0123456789abcdef1"]
        approved_source_security_group_ids = { "firehose" = "sg-0123456789abcdef0" }
      }
    }
  }
  expect_failures = [var.log_analytics_collection]
}
