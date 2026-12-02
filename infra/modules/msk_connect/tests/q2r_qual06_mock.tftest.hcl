mock_provider "aws" {}

variables {
  scope = { "project" : "fixture", "environment" : "dev", "partition" : "aws", "region" : "ca-central-1", "account_id" : "000000000000" }
}

run "synthetic_selected" {
  command = plan
  variables {
    configuration = {
      "name" : "fixture-dev-connect",
      "artifact_bucket_arn" : "arn:aws:s3:::fixture-artefacts-do-not-use",
      "artifact_key" : "fixture/connect-not-deployable.zip",
      "artifact_version" : "fixture-not-an-s3-version",
      "mcu_count" : 1,
      "worker_count" : 1,
      "plugin_revision" : 1,
      "approved_connect_version" : "3.7.x",
      "execution_role_arn" : "arn:aws:iam::000000000000:role/fixture-dev-connect",
      "bootstrap_servers" : "broker.fixture.invalid:9098",
      "subnets" : [
        "subnet-00000000000000001",
        "subnet-00000000000000002"
      ],
      "security_groups" : [
        "sg-00000000000000001"
      ],
      "connector_configuration" : {
        "connector.class" : "fixture.NotDeployable",
        "tasks.max" : "1"
      }
    }
  }
  assert {
    condition     = one(aws_mskconnect_connector.this["candidate"].kafka_cluster_client_authentication).authentication_type == "IAM" && one(aws_mskconnect_connector.this["candidate"].kafka_cluster_encryption_in_transit).encryption_type == "TLS" && one(one(aws_mskconnect_connector.this["candidate"].plugin).custom_plugin).revision == 1
    error_message = "The connector must keep IAM, TLS, and the fixed plugin revision."
  }
}

run "reject_outside_contract" {
  command = plan
  variables {
    configuration = {
      "name" : "fixture-dev-connect",
      "artifact_bucket_arn" : "arn:aws:s3:::fixture-artefacts-do-not-use",
      "artifact_key" : "fixture/connect-not-deployable.zip",
      "artifact_version" : "fixture-not-an-s3-version",
      "mcu_count" : 1,
      "worker_count" : 1,
      "plugin_revision" : 1,
      "approved_connect_version" : "3.7.x",
      "execution_role_arn" : "arn:aws:iam::000000000000:role/fixture-dev-connect",
      "bootstrap_servers" : "broker.fixture.invalid:9092",
      "subnets" : [
        "subnet-00000000000000001",
        "subnet-00000000000000002"
      ],
      "security_groups" : [
        "sg-00000000000000001"
      ],
      "connector_configuration" : {
        "connector.class" : "fixture.NotDeployable",
        "tasks.max" : "1"
      }
    }
  }
  expect_failures = [var.configuration]
}
