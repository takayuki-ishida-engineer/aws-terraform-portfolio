mock_provider "aws" {}

variables {
  scope = { project = "fixture", environment = "dev", partition = "aws", region = "ca-central-1", account_id = "000000000000" }
}

run "synthetic_private_canary_stopped" {
  command = plan
  variables {
    configuration = {
      name               = "fixture-dev-canary"
      bucket_location    = "s3://fixture-canary-artifacts-do-not-use/results/"
      code_bucket        = "fixture-canary-code-do-not-use"
      code_key           = "fixture/not-deployable.zip"
      code_version       = "fixture-not-an-s3-version"
      execution_role_arn = "arn:aws:iam::000000000000:role/fixture-dev-canary"
      runtime_version    = "syn-nodejs-puppeteer-fixture"
      endpoint           = "https://health.example.invalid/health"
      private_subnet_ids = ["subnet-00000000000000001", "subnet-00000000000000002"]
      security_group_ids = ["sg-00000000000000001"]
    }
  }
  assert {
    condition = (
      length(aws_synthetics_canary.this) == 1 &&
      !aws_synthetics_canary.this["candidate"].start_canary &&
      aws_synthetics_canary.this["candidate"].s3_version == "fixture-not-an-s3-version" &&
      length(one(aws_synthetics_canary.this["candidate"].vpc_config).subnet_ids) == 2 &&
      length(one(aws_synthetics_canary.this["candidate"].vpc_config).security_group_ids) == 1 &&
      !one(aws_synthetics_canary.this["candidate"].vpc_config).ipv6_allowed_for_dual_stack &&
      one(aws_synthetics_canary.this["candidate"].run_config).environment_variables["CANARY_ENDPOINT"] == "https://health.example.invalid/health"
    )
    error_message = "The synthetic canary must stay stopped, versioned, and restricted to the configured private IPv4 network."
  }
}

run "reject_unversioned_code" {
  command = plan
  variables {
    configuration = {
      name               = "fixture-dev-canary"
      bucket_location    = "s3://fixture-canary-artifacts-do-not-use/results/"
      code_bucket        = "fixture-canary-code-do-not-use"
      code_key           = "fixture/not-deployable.zip"
      code_version       = ""
      execution_role_arn = "arn:aws:iam::000000000000:role/fixture-dev-canary"
      runtime_version    = "syn-nodejs-puppeteer-fixture"
      private_subnet_ids = ["subnet-00000000000000001", "subnet-00000000000000002"]
      security_group_ids = ["sg-00000000000000001"]
    }
  }
  expect_failures = [var.configuration]
}
