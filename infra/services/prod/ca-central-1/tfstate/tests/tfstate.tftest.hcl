mock_provider "aws" {}

# Synthetic provider-computed identity; this never contacts or creates an AWS bucket.
override_resource {
  target          = module.state_bucket.aws_s3_bucket.this
  override_during = plan
  values = {
    acl           = ""
    policy        = ""
    bucket_prefix = ""
    id            = "test-prod-s3-tfstate"
    arn           = "arn:aws:s3:::test-prod-s3-tfstate"
  }
}

variables {
  project = "test"
  # LR01 synthetic identifier, only for this offline AWS mock. Never use for live input.
  aws_account_id = "123456789012"
}

run "bootstrap_state_bucket" {
  command = plan

  # Bucket protections and tags are verified from the plan by tests/check_prod_events.py.

  assert {
    condition = output.backend_settings == {
      bucket       = "test-prod-s3-tfstate"
      region       = "ca-central-1"
      use_lockfile = true
      encrypt      = true
      keys = {
        network              = "test/prod/ca-central-1/network/terraform.tfstate"
        platform             = "test/prod/ca-central-1/platform/terraform.tfstate"
        "serverless-api"     = "test/prod/ca-central-1/serverless-api/terraform.tfstate"
        api                  = "test/prod/ca-central-1/api/terraform.tfstate"
        "developer-access"   = "test/prod/ca-central-1/developer-access/terraform.tfstate"
        registry             = "test/prod/ca-central-1/registry/terraform.tfstate"
        kms                  = "test/prod/ca-central-1/kms/terraform.tfstate"
        access               = "test/prod/ca-central-1/access/terraform.tfstate"
        "security-baseline"  = "test/prod/ca-central-1/security-baseline/terraform.tfstate"
        "network-protection" = "test/prod/ca-central-1/network-protection/terraform.tfstate"
        edge                 = "test/prod/ca-central-1/edge/terraform.tfstate"
        database             = "test/prod/ca-central-1/database/terraform.tfstate"
        observability        = "test/prod/ca-central-1/observability/terraform.tfstate"
        "ops-automation"     = "test/prod/ca-central-1/ops-automation/terraform.tfstate"
        backup               = "test/prod/ca-central-1/backup/terraform.tfstate"
        "data-streaming"     = "test/prod/ca-central-1/data-streaming/terraform.tfstate"
        "data-warehouse"     = "test/prod/ca-central-1/data-warehouse/terraform.tfstate"
        "platform-addons"    = "test/prod/ca-central-1/platform-addons/terraform.tfstate"
        "ec2-service"        = "test/prod/ca-central-1/ec2-service/terraform.tfstate"
      }
    }
    error_message = "backend_settings must give the bucket, Region, native locking, encryption and one <project>/prod/ca-central-1/<root>/terraform.tfstate key per root."
  }

  assert {
    condition     = output.bucket_name == "test-prod-s3-tfstate" && output.bucket_arn == "arn:aws:s3:::test-prod-s3-tfstate"
    error_message = "Outputs must expose the actual bucket name and ARN."
  }
}

run "caller_tags_pass_through" {
  command = plan

  variables {
    tags = { owner = "platform" }
  }

  # Root assertions see only module outputs; tests/check_prod_events.py verifies the
  # planned bucket tags and every fixed protection from the actual plan events.
  assert {
    condition     = output.bucket_name == "test-prod-s3-tfstate"
    error_message = "Caller tags must not change the derived bucket name."
  }
}

run "rejects_invalid_project" {
  command = plan

  variables {
    project = "aws-proj"
  }

  expect_failures = [var.project]
}

run "rejects_long_project" {
  command = plan

  variables {
    project = "projectname1"
  }

  expect_failures = [var.project]
}

run "rejects_invalid_account" {
  command = plan

  variables {
    aws_account_id = "12345"
  }

  expect_failures = [var.aws_account_id]
}

run "rejects_reserved_tag" {
  command = plan

  variables {
    tags = { managed = "manual" }
  }

  expect_failures = [var.tags]
}

run "rejects_zero_account" {
  command = plan
  variables {
    aws_account_id = "000000000000"
  }
  expect_failures = [var.aws_account_id]
}

run "accepts_tag_limit" {
  command = plan
  variables {
    tags = { for n in range(45) : format("k%02d", n) => "v" }
  }
  assert {
    condition     = output.bucket_name == "test-prod-s3-tfstate"
    error_message = "Exactly 45 user keys must not change the derived bucket name."
  }
}

run "rejects_too_many_tags" {
  command = plan
  variables {
    tags = { for n in range(46) : format("k%02d", n) => "v" }
  }
  expect_failures = [var.tags]
}
