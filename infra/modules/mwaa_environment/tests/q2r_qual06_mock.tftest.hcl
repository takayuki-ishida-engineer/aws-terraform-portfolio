mock_provider "aws" {}

variables {
  scope = { "project" : "fixture", "environment" : "dev", "partition" : "aws", "region" : "ca-central-1", "account_id" : "000000000000" }
}

run "synthetic_selected" {
  command = plan
  variables {
    configuration = {
      "name" : "fixture-dev-airflow",
      "approved_airflow_version" : "3.3.1",
      "environment_class" : "mw1.small",
      "execution_role_arn" : "arn:aws:iam::000000000000:role/fixture-dev-airflow",
      "kms_key_arn" : "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000001",
      "source_bucket_arn" : "arn:aws:s3:::fixture-artefacts-do-not-use",
      "dag_path" : "fixture/not-deployable/dags",
      "requirements_path" : "fixture/not-deployable/requirements.txt",
      "requirements_object_version" : "fixture-not-an-s3-version",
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
    condition     = aws_mwaa_environment.this["candidate"].webserver_access_mode == "PRIVATE_ONLY" && aws_mwaa_environment.this["candidate"].requirements_s3_object_version == "fixture-not-an-s3-version" && aws_mwaa_environment.this["candidate"].kms_key == "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000001"
    error_message = "MWAA must remain private and use versioned requirements and the explicit CMK."
  }
}

run "reject_outside_contract" {
  command = plan
  variables {
    configuration = {
      "name" : "fixture-dev-airflow",
      "approved_airflow_version" : "3.3.1",
      "environment_class" : "mw1.small",
      "execution_role_arn" : "arn:aws:iam::000000000000:role/fixture-dev-airflow",
      "kms_key_arn" : "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000001",
      "source_bucket_arn" : "arn:aws:s3:::fixture-artefacts-do-not-use",
      "dag_path" : "fixture/not-deployable/dags",
      "requirements_path" : "fixture/not-deployable/requirements.txt",
      "requirements_object_version" : "",
      "subnet_ids" : [
        "subnet-00000000000000001",
        "subnet-00000000000000002"
      ],
      "security_group_ids" : [
        "sg-00000000000000001"
      ]
    }
  }
  expect_failures = [var.configuration]
}
