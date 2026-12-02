mock_provider "aws" {}

variables {
  scope = { "project" : "fixture", "environment" : "dev", "partition" : "aws", "region" : "ca-central-1", "account_id" : "000000000000" }
}

run "synthetic_selected" {
  command = plan
  variables {
    configuration = {
      "name" : "fixture-dev-emr",
      "approved_release_label" : "emr-fixture-unavailable",
      "subnet_ids" : [
        "subnet-00000000000000001",
        "subnet-00000000000000002"
      ],
      "security_group_ids" : [
        "sg-00000000000000001"
      ]
    }
  }
  assert {
    condition     = aws_emrserverless_application.this["candidate"].type == "SPARK" && !one(aws_emrserverless_application.this["candidate"].auto_start_configuration).enabled && length(one(aws_emrserverless_application.this["candidate"].network_configuration).subnet_ids) == 2
    error_message = "The Spark application must use the configured private network and remain stopped."
  }
}

run "reject_outside_contract" {
  command = plan
  variables {
    configuration = {
      "name" : "fixture-dev-emr",
      "approved_release_label" : "emr-fixture-unavailable",
      "subnet_ids" : [],
      "security_group_ids" : [
        "sg-00000000000000001"
      ]
    }
  }
  expect_failures = [var.configuration]
}
