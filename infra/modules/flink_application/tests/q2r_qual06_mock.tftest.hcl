mock_provider "aws" {}

variables {
  scope = { "project" : "fixture", "environment" : "dev", "partition" : "aws", "region" : "ca-central-1", "account_id" : "000000000000" }
}

run "synthetic_selected" {
  command = plan
  variables {
    configuration = {
      "name" : "fixture-dev-flink",
      "runtime" : "FLINK-2_2",
      "role_arn" : "arn:aws:iam::000000000000:role/fixture-dev-flink",
      "artifact_bucket_arn" : "arn:aws:s3:::fixture-artefacts-do-not-use",
      "artifact_key" : "fixture/flink-not-deployable.zip",
      "artifact_version" : "fixture-not-an-s3-version"
    }
  }
  assert {
    condition     = aws_kinesisanalyticsv2_application.this["candidate"].runtime_environment == "FLINK-2_2" && one(one(one(one(aws_kinesisanalyticsv2_application.this["candidate"].application_configuration).application_code_configuration).code_content).s3_content_location).object_version == "fixture-not-an-s3-version"
    error_message = "Flink must use the selected runtime and a versioned code object."
  }
}

run "reject_outside_contract" {
  command = plan
  variables {
    configuration = {
      "name" : "fixture-dev-flink",
      "runtime" : "FLINK-2_2",
      "role_arn" : "arn:aws:iam::000000000000:role/fixture-dev-flink",
      "artifact_bucket_arn" : "arn:aws:s3:::fixture-artefacts-do-not-use",
      "artifact_key" : "fixture/flink-not-deployable.zip",
      "artifact_version" : ""
    }
  }
  expect_failures = [var.configuration]
}
