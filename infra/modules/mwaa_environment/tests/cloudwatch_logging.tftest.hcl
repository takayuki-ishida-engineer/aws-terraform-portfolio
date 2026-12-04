mock_provider "aws" {}

variables {
  scope = { "project" : "fixture", "environment" : "dev", "partition" : "aws", "region" : "ca-central-1", "account_id" : "000000000000" }
}

run "all_five_log_types_enabled_at_info" {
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
    condition = alltrue([
      for component in [
        aws_mwaa_environment.this["candidate"].logging_configuration[0].dag_processing_logs[0],
        aws_mwaa_environment.this["candidate"].logging_configuration[0].scheduler_logs[0],
        aws_mwaa_environment.this["candidate"].logging_configuration[0].task_logs[0],
        aws_mwaa_environment.this["candidate"].logging_configuration[0].webserver_logs[0],
        aws_mwaa_environment.this["candidate"].logging_configuration[0].worker_logs[0],
      ] : component.enabled && component.log_level == "INFO"
    ])
    error_message = "All five MWAA CloudWatch log types must be enabled at INFO."
  }
}
